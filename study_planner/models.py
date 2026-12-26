from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def now():
    return datetime.now()

# every table gets created_at / updated_at from this
class Timestamped:
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=now,
        server_default=db.func.current_timestamp(),
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=now,
        onupdate=now,
        server_default=db.func.current_timestamp(),
    )

class Student(Timestamped, db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    login_id = db.Column(db.String(50), unique=True, index=True)
    email = db.Column(db.String(120), unique=True, index=True)
    password_hash = db.Column(db.String(255))

    profile = db.relationship(
        "Profile",
        back_populates="student",
        uselist=False,
        cascade="all, delete-orphan",
    )

class Profile(Timestamped, db.Model):
    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id"),
        nullable=False,
        unique=True,
    )
    daily_minutes = db.Column(db.Integer, nullable=False, default=120)
    weekend_minutes = db.Column(db.Integer, nullable=False, default=150)
    start_time = db.Column(db.String(5), nullable=False, default="17:00")

    student = db.relationship("Student", back_populates="profile")

    __table_args__ = (
        db.CheckConstraint("daily_minutes BETWEEN 25 AND 720"),
        db.CheckConstraint("weekend_minutes BETWEEN 25 AND 720"),
    )

class Subject(Timestamped, db.Model):
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(100), nullable=False)
    color = db.Column(db.String(7), nullable=False, default="#6366f1")

    topics = db.relationship(
        "Topic",
        back_populates="subject",
        cascade="all, delete-orphan",
        order_by="Topic.id",
    )
    exams = db.relationship(
        "Exam",
        back_populates="subject",
        cascade="all, delete-orphan",
        order_by="Exam.exam_date",
    )

    __table_args__ = (
        db.UniqueConstraint("student_id", "name"),
    )

class Topic(Timestamped, db.Model):
    __tablename__ = "topics"

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.id"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(120), nullable=False)
    difficulty = db.Column(db.Integer, nullable=False, default=3)
    importance = db.Column(db.Integer, nullable=False, default=3)
    completed = db.Column(db.Boolean, nullable=False, default=False)

    subject = db.relationship("Subject", back_populates="topics")

    __table_args__ = (
        db.CheckConstraint("difficulty BETWEEN 1 AND 5"),
        db.CheckConstraint("importance BETWEEN 1 AND 5"),
    )

class Exam(Timestamped, db.Model):
    __tablename__ = "exams"

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.id"),
        nullable=False,
        index=True,
    )
    exam_date = db.Column(db.Date, nullable=False, index=True)
    label = db.Column(db.String(100), nullable=False)

    subject = db.relationship("Subject", back_populates="exams")

class StudyPlan(Timestamped, db.Model):
    __tablename__ = "study_plans"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id"),
        nullable=False,
        index=True,
    )
    first_day = db.Column(db.Date, nullable=False)
    days = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.CheckConstraint("days BETWEEN 1 AND 14"),
    )

class StudySession(Timestamped, db.Model):
    __tablename__ = "study_sessions"

    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(
        db.Integer,
        db.ForeignKey("study_plans.id"),
        nullable=True,
        index=True,
    )
    topic_id = db.Column(
        db.Integer,
        db.ForeignKey("topics.id"),
        nullable=False,
        index=True,
    )
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    minutes = db.Column(db.Integer, nullable=False)
    actual_minutes = db.Column(db.Integer)
    status = db.Column(db.String(16), nullable=False, default="planned")
    started_at = db.Column(db.DateTime)
    notes = db.Column(db.Text, nullable=False, default="")

    topic = db.relationship("Topic")

    __table_args__ = (
        db.CheckConstraint("minutes BETWEEN 25 AND 180"),
        db.CheckConstraint("status IN ('planned', 'active', 'completed')"),
    )

class ProgressRecord(Timestamped, db.Model):
    __tablename__ = "progress_records"

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(
        db.Integer,
        db.ForeignKey("topics.id"),
        nullable=False,
        index=True,
    )
    score = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(
        db.DateTime,
        nullable=False,
        default=now,
        index=True,
    )

    topic = db.relationship("Topic")

    __table_args__ = (
        db.CheckConstraint("score BETWEEN 0 AND 100"),
    )

class Recommendation(Timestamped, db.Model):
    __tablename__ = "recommendations"

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(
        db.Integer,
        db.ForeignKey("topics.id"),
        nullable=False,
        index=True,
    )
    priority = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(30), nullable=False)
    explanation = db.Column(db.String(300), nullable=False)

    topic = db.relationship("Topic")

class Notification(Timestamped, db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id"),
        nullable=False,
        index=True,
    )
    event_key = db.Column(db.String(150), nullable=False)
    message = db.Column(db.String(250), nullable=False)
    read_at = db.Column(db.DateTime)

    __table_args__ = (
        db.UniqueConstraint("student_id", "event_key"),
    )