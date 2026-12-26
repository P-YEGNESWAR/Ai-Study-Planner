from datetime import date, datetime, time, timedelta

import click
from flask import current_app

from . import workspace
from .models import (
    Exam,
    Profile,
    ProgressRecord,
    Student,
    StudySession,
    Subject,
    Topic,
    db,
)
from .services.planning import generate

# subject name, colour, exam in how many days, topics
# each topic is: name, difficulty, importance, already completed?
DEMO = [
    ("Database Management", "#6366f1", 8, [
        ("Relational models", 2, 4, True),
        ("Normalization", 4, 5, False),
        ("SQL joins", 3, 5, False),
        ("Transactions", 4, 4, False),
    ]),
    ("Data Structures", "#a855f7", 13, [
        ("Arrays and lists", 2, 3, True),
        ("Stacks and queues", 3, 4, True),
        ("Binary search", 3, 4, False),
        ("Trees and traversal", 5, 5, False),
    ]),
    ("Operating Systems", "#10b981", 17, [
        ("Process scheduling", 4, 5, False),
        ("Memory management", 4, 4, False),
        ("Deadlock", 3, 4, False),
    ]),
    ("Engineering Mathematics", "#f97316", 22, [
        ("Derivatives", 3, 4, True),
        ("Integration", 4, 4, False),
        ("Matrices", 3, 3, False),
    ]),
]

def seed_demo():
    # don't touch a workspace that already has subjects
    if workspace.subjects().first():
        return False

    student = workspace.active_student()
    if student is None:
        student = Student(name="Aarav Sharma", profile=Profile())
        db.session.add(student)
        db.session.flush()
        current_app.config["ACTIVE_STUDENT_ID"] = student.id

    student.name = "Aarav Sharma"
    student.profile.daily_minutes = 120
    student.profile.weekend_minutes = 150
    student.profile.start_time = "17:00"

    today = date.today()
    topics = []

    for name, color, exam_in_days, entries in DEMO:
        subject = Subject(student_id=student.id, name=name, color=color)
        db.session.add(subject)

        exam = Exam(
            subject=subject,
            label=name + " exam",
            exam_date=today + timedelta(days=exam_in_days),
        )
        db.session.add(exam)

        for title, difficulty, importance, completed in entries:
            topic = Topic(
                subject=subject,
                name=title,
                difficulty=difficulty,
                importance=importance,
                completed=completed,
            )
            db.session.add(topic)
            topics.append(topic)

    db.session.flush()

    # some old practice scores, so the charts and model have data to show
    scores = [82, 68, 74, 61, 87, 79, 71, 64, 73, 69, 76, 85, 63, 77, 72, 80]
    for i, score in enumerate(scores):
        record = ProgressRecord(
            topic_id=topics[i % len(topics)].id,
            score=score,
            recorded_at=datetime.now() - timedelta(days=len(scores) - i, hours=1),
        )
        db.session.add(record)

    # one completed session per day for the last week
    for i in range(1, 8):
        day = today - timedelta(days=i)
        session = StudySession(
            topic_id=topics[(i * 3) % len(topics)].id,
            starts_at=datetime.combine(day, time(16, 0)),
            minutes=50,
            actual_minutes=[45, 50, 40, 55][i % 4],
            status="completed",
            started_at=datetime.combine(day, time(16, 0)),
            notes="Reviewed class notes and practice examples.",
        )
        db.session.add(session)

    db.session.commit()

    generate(today, 7)
    return True

def register_commands(app):
    @app.cli.command("seed-demo")
    def seed_command():
        """Add demonstration data to an empty workspace."""
        if seed_demo():
            click.echo("Demo workspace created.")
        else:
            click.echo("Workspace already contains subjects. No changes made.")