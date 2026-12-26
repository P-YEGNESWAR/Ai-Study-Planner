from datetime import date, datetime, timedelta

import pandas as pd

from .. import workspace
from ..models import Exam, Notification, ProgressRecord, StudySession, Subject, db
from .priority import rank_topics

def dashboard_data(today=None):
    if today is None:
        today = date.today()

    subjects = workspace.subjects().order_by(Subject.id).all()
    topics = workspace.topics().all()
    sessions = workspace.sessions().order_by(StudySession.starts_at).all()
    exams = (
        workspace.exams()
        .filter(Exam.exam_date >= today)
        .order_by(Exam.exam_date)
        .all()
    )
    records = workspace.records().order_by(ProgressRecord.recorded_at).all()

    completed = 0
    for topic in topics:
        if topic.completed:
            completed += 1

    if topics:
        percent = round(100 * completed / len(topics))
    else:
        percent = 0

    # Monday to Sunday of this week
    monday = today - timedelta(days=today.weekday())
    days = [monday + timedelta(days=i) for i in range(7)]

    rows = []
    for session in sessions:
        if session.status != "completed":
            continue

        session_day = (session.started_at or session.starts_at).date()
        if monday <= session_day <= days[-1]:
            minutes = session.actual_minutes or session.minutes
            rows.append({"day": session_day, "minutes": minutes})

    frame = pd.DataFrame(rows, columns=["day", "minutes"])
    if frame.empty:
        totals = {}
    else:
        totals = frame.groupby("day")["minutes"].sum().to_dict()

    week_values = []
    for day in days:
        hours = float(totals.get(day, 0)) / 60
        week_values.append(round(hours, 2))

    subject_progress = []
    for subject in subjects:
        done = 0
        for topic in subject.topics:
            if topic.completed:
                done += 1

        total = len(subject.topics)
        if total:
            subject_percent = round(100 * done / total)
        else:
            subject_percent = 0

        subject_progress.append({
            "name": subject.name,
            "color": subject.color,
            "done": done,
            "total": total,
            "percent": subject_percent,
        })

    today_sessions = []
    completed_sessions = 0
    for session in sessions:
        if session.starts_at.date() == today:
            today_sessions.append(session)
        if session.status == "completed":
            completed_sessions += 1

    recent_records = records[-12:]

    return {
        "subjects": subjects,
        "topics": topics,
        "sessions": sessions,
        "exams": exams,
        "today_sessions": today_sessions,
        "completed": completed,
        "total": len(topics),
        "percent": percent,
        "week_hours": round(sum(week_values), 1),
        "week_labels": [day.strftime("%a") for day in days],
        "week_values": week_values,
        "completed_sessions": completed_sessions,
        "subject_progress": subject_progress,
        "score_labels": [
            record.recorded_at.strftime("%d %b")
            for record in recent_records
        ],
        "score_values": [
            round(record.score, 1)
            for record in recent_records
        ],
    }

def refresh_notifications():
    today = date.today()
    events = []

    # exams in the next 7 days
    upcoming_exams = workspace.exams().filter(
        Exam.exam_date.between(today, today + timedelta(days=7))
    ).all()
    for exam in upcoming_exams:
        key = "exam-" + str(exam.id) + "-" + str(exam.exam_date)
        message = (
            exam.label
            + " is coming up on "
            + exam.exam_date.strftime("%d %b")
            + "."
        )
        events.append((key, message))

    # sessions starting in the next 24 hours
    now = datetime.now()
    upcoming_sessions = workspace.sessions().filter(
        StudySession.status == "planned",
        StudySession.starts_at >= now,
        StudySession.starts_at <= now + timedelta(hours=24),
    ).all()
    for session in upcoming_sessions:
        key = "session-" + str(session.id) + "-" + session.starts_at.isoformat()
        message = (
            session.topic.name
            + " is scheduled for "
            + session.starts_at.strftime("%d %b, %H:%M")
            + "."
        )
        events.append((key, message))

    # top 3 topics to review today
    for item in rank_topics(today)[:3]:
        topic = item["topic"]
        key = "topic-" + str(topic.id) + "-" + str(today)
        message = "Review " + topic.name + " in " + topic.subject.name + "."
        events.append((key, message))

    existing = set()
    notifications = Notification.query.filter_by(
        student_id=workspace.active_id()
    ).all()
    for notification in notifications:
        existing.add(notification.event_key)

    for key, message in events:
        if key not in existing:
            notification = Notification(
                student_id=workspace.active_id(),
                event_key=key,
                message=message,
            )
            db.session.add(notification)

    db.session.commit()
