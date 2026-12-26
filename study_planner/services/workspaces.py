from sqlalchemy import or_

from ..models import (
    Notification,
    ProgressRecord,
    Recommendation,
    StudyPlan,
    StudySession,
    Subject,
    Topic,
    db,
)

def remove_workspace(student):
    # Delete a workspace and everything linked to it.
    # Children have to go first, otherwise the foreign keys complain.

    subjects = Subject.query.filter(
        Subject.student_id == student.id
    ).all()
    subject_ids = [subject.id for subject in subjects]

    topics = Topic.query.filter(
        Topic.subject_id.in_(subject_ids)
    ).all()
    topic_ids = [topic.id for topic in topics]

    plans = StudyPlan.query.filter(
        StudyPlan.student_id == student.id
    ).all()
    plan_ids = [plan.id for plan in plans]

    StudySession.query.filter(
        or_(
            StudySession.topic_id.in_(topic_ids),
            StudySession.plan_id.in_(plan_ids),
        )
    ).delete(synchronize_session=False)

    ProgressRecord.query.filter(
        ProgressRecord.topic_id.in_(topic_ids)
    ).delete(synchronize_session=False)

    Recommendation.query.filter(
        Recommendation.topic_id.in_(topic_ids)
    ).delete(synchronize_session=False)

    StudyPlan.query.filter(
        StudyPlan.student_id == student.id
    ).delete(synchronize_session=False)

    Notification.query.filter(
        Notification.student_id == student.id
    ).delete(synchronize_session=False)

    # deleting a subject also deletes its topics and exams
    for subject in subjects:
        db.session.delete(subject)

    db.session.delete(student)
    db.session.commit()