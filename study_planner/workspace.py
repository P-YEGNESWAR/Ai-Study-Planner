# Helpers to get data for whichever workspace is selected right now.
# This is just a display preference for the local app, not a login system.

from flask import current_app, has_request_context, session

from .models import (
    Exam,
    ProgressRecord,
    Student,
    StudySession,
    Subject,
    Topic,
    db,
)

def active_id():
    if has_request_context():
        return session.get("student_id")
    return current_app.config.get("ACTIVE_STUDENT_ID", 1)

def active_student():
    student_id = active_id()
    if student_id is None:
        return None
    return db.session.get(Student, student_id)

def subjects():
    return Subject.query.filter(
        Subject.student_id == active_id()
    )

def topics():
    return Topic.query.join(Subject).filter(
        Subject.student_id == active_id()
    )

def exams():
    return Exam.query.join(Subject).filter(
        Subject.student_id == active_id()
    )

def sessions():
    return (
        StudySession.query
        .join(Topic)
        .join(Subject)
        .filter(Subject.student_id == active_id())
    )

def records():
    return (
        ProgressRecord.query
        .join(Topic)
        .join(Subject)
        .filter(Subject.student_id == active_id())
    )