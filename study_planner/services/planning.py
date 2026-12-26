from datetime import datetime, time, timedelta

from .. import workspace
from ..models import Recommendation, StudyPlan, StudySession, db
from .priority import days_left, rank_topics

BREAK = 10  # minutes between sessions

def capacity(day, profile):
    if day.weekday() >= 5:  # Saturday or Sunday
        return profile.weekend_minutes
    return profile.daily_minutes

def interval_end(session):
    return session.starts_at + timedelta(minutes=session.minutes)

def conflicts(start, minutes, sessions, exclude=None):
    end = start + timedelta(minutes=minutes)
    gap = timedelta(minutes=BREAK)

    for session in sessions:
        if exclude is not None and session.id == exclude:
            continue

        # too close to this session, including its break
        if start < interval_end(session) + gap and end + gap > session.starts_at:
            return True

    return False

def validate_slot(start, minutes, exclude=None):
    if minutes < 25 or minutes > 180:
        return "Choose a duration between 25 and 180 minutes."

    end = start + timedelta(minutes=minutes)
    if start.date() != end.date():
        return "A session must finish on the same day."

    sessions = workspace.sessions().all()

    if conflicts(start, minutes, sessions, exclude):
        return "This time overlaps another session or its 10-minute break."

    used = 0
    for session in sessions:
        if session.id == exclude:
            continue
        if session.starts_at.date() == start.date():
            used += session.minutes

    profile = workspace.active_student().profile
    if used + minutes > capacity(start.date(), profile):
        return "This session exceeds your daily study capacity."

    return None

def generate(first_day, days, clock=None):
    if clock is None:
        clock = datetime.now()

    profile = workspace.active_student().profile
    end_day = first_day + timedelta(days=days)

    # remove old planned sessions in this range,
    # but never touch completed or active ones
    old_sessions = (
        workspace.sessions()
        .filter(
            StudySession.status == "planned",
            StudySession.starts_at >= datetime.combine(first_day, time.min),
            StudySession.starts_at < datetime.combine(end_day, time.min),
        )
        .all()
    )
    for session in old_sessions:
        if session.starts_at >= clock:
            db.session.delete(session)
    db.session.flush()

    sessions = workspace.sessions().all()
    ranked = rank_topics(first_day)

    plan = StudyPlan(
        student_id=workspace.active_id(),
        first_day=first_day,
        days=days,
    )
    db.session.add(plan)
    db.session.flush()

    for item in ranked:
        recommendation = Recommendation(
            topic_id=item["topic"].id,
            priority=item["priority"],
            method=item["method"],
            explanation=item["explanation"],
        )
        db.session.add(recommendation)

    deadlines = {}
    for item in ranked:
        deadlines[item["topic"].id] = days_left(item["topic"], first_day)

    counts = {}  # how many times each topic is already scheduled
    made = 0

    for offset in range(days):
        day = first_day + timedelta(days=offset)
        if day < clock.date():
            continue

        hour, minute = map(int, profile.start_time.split(":"))
        cursor = datetime.combine(day, time(hour, minute))

        # if today has already started, begin a bit from now
        if day == clock.date() and cursor < clock:
            cursor = (clock + timedelta(minutes=5)).replace(
                second=0,
                microsecond=0,
            )

        limit = datetime.combine(day, time.max)

        used = 0
        for session in sessions:
            if session.starts_at.date() == day:
                used += session.minutes

        while used + 25 <= capacity(day, profile):
            if cursor + timedelta(minutes=25) > limit:
                break

            # only topics whose exam hasn't passed yet
            candidates = []
            for item in ranked:
                deadline = deadlines[item["topic"].id]
                if deadline is None or offset < deadline:
                    candidates.append(item)

            if not candidates:
                break

            # highest priority first, but spread repeats out
            def adjusted_priority(item):
                repeats = counts.get(item["topic"].id, 0)
                return item["priority"] / (1 + 0.55 * repeats)

            item = max(candidates, key=adjusted_priority)

            remaining = capacity(day, profile) - used
            minutes_left_today = int((limit - cursor).total_seconds() // 60)
            duration = min(50, remaining, minutes_left_today)

            # avoid leaving a useless gap smaller than 25 minutes
            leftover = remaining - duration
            if 0 < leftover < 25:
                shorter = duration - (25 - leftover)
                if shorter >= 25:
                    duration = shorter

            if duration < 25:
                break

            if conflicts(cursor, duration, sessions):
                cursor += timedelta(minutes=5)
                continue

            session = StudySession(
                plan_id=plan.id,
                topic_id=item["topic"].id,
                starts_at=cursor,
                minutes=duration,
                status="planned",
                notes="",
            )
            db.session.add(session)
            sessions.append(session)

            topic_id = item["topic"].id
            counts[topic_id] = counts.get(topic_id, 0) + 1
            used += duration
            made += 1

            cursor += timedelta(minutes=duration + BREAK)

    db.session.commit()
    return made