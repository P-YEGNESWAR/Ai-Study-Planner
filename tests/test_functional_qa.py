"""Functional regression scenarios for the local study workspace."""

from datetime import date, datetime, time, timedelta
from unittest.mock import patch

import pytest

from study_planner import workspace
from study_planner.models import (
    db,
    Subject,
    Topic,
    Exam,
    StudySession,
    ProgressRecord,
    Notification,
    StudyPlan,
)
from study_planner.services.planning import (
    generate,
    conflicts,
    validate_slot,
    capacity,
)
from study_planner.services.analytics import dashboard_data, refresh_notifications
from study_planner.services.priority import rank_topics
from study_planner.services.assistant import local_answer, answer

@pytest.fixture
def syllabus(app):
    with app.app_context():
        subject = Subject(student_id=1, name="Calculus", color="#3568d4")
        topic = Topic(
            subject=subject,
            name="Derivatives",
            difficulty=4,
            importance=5,
        )
        exam = Exam(
            subject=subject,
            label="Final",
            exam_date=date.today() + timedelta(days=5),
        )

        db.session.add_all([topic, exam])
        db.session.commit()

        return subject.id, topic.id

def test_qa_01_duplicate_subject_feedback(client, syllabus):
    response = client.post(
        "/subjects",
        data={"name": "Calculus", "color": "#3568d4"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"already exists" in response.data

@pytest.mark.parametrize(
    "difficulty,importance",
    [(0, 3), (6, 3), (3, 0), (3, 6), ("", 3)],
)
def test_qa_02_topic_range_feedback(app, client, syllabus, difficulty, importance):
    subject_id, _ = syllabus

    response = client.post(
        f"/subjects/{subject_id}/topics",
        data={
            "name": "Limits",
            "difficulty": difficulty,
            "importance": importance,
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"notice-error" in response.data

    with app.app_context():
        assert Topic.query.count() == 1

@pytest.mark.parametrize("score", ["-1", "101", "nan", "abc"])
def test_qa_03_score_range_feedback(app, client, syllabus, score):
    _, topic_id = syllabus

    response = client.post(
        f"/topics/{topic_id}/progress",
        data={"score": score},
        follow_redirects=True,
    )

    assert b"notice-error" in response.data

    with app.app_context():
        assert ProgressRecord.query.count() == 0

@pytest.mark.parametrize("score", [0, 100, 72.5])
def test_qa_04_score_boundaries(app, client, syllabus, score):
    _, topic_id = syllabus

    client.post(f"/topics/{topic_id}/progress", data={"score": score})

    with app.app_context():
        assert ProgressRecord.query.one().score == score

def test_qa_05_generated_blocks_respect_deadline_and_budget(app, syllabus):
    _, topic_id = syllabus
    first_day = date.today() + timedelta(days=1)

    with app.app_context():
        assert generate(first_day, 10) > 0

        items = workspace.sessions().order_by(StudySession.starts_at).all()
        exam_day = Exam.query.one().exam_date

        for index, item in enumerate(items):
            assert item.topic_id == topic_id
            assert first_day <= item.starts_at.date() < exam_day
            assert 25 <= item.minutes <= 50
            assert not conflicts(item.starts_at, item.minutes, items[:index])

        profile = workspace.active_student().profile

        for day in {item.starts_at.date() for item in items}:
            planned = sum(
                item.minutes for item in items if item.starts_at.date() == day
            )
            assert planned <= capacity(day, profile)

def test_qa_06_regeneration_keeps_recorded_work(app, syllabus):
    first_day = date.today() + timedelta(days=1)

    with app.app_context():
        generate(first_day, 2)

        items = workspace.sessions().order_by(StudySession.starts_at).all()
        items[0].status = "completed"
        items[0].actual_minutes = 31
        items[1].status = "active"
        items[1].started_at = datetime.now()

        completed_id = items[0].id
        active_id = items[1].id
        db.session.commit()

        generate(first_day, 2)

        assert db.session.get(StudySession, completed_id).actual_minutes == 31
        assert db.session.get(StudySession, active_id).status == "active"
        assert StudyPlan.query.count() == 2

def test_qa_07_manual_break_boundary(app, syllabus):
    _, topic_id = syllabus
    start = datetime.combine(date.today() + timedelta(days=2), time(17))

    with app.app_context():
        db.session.add(
            StudySession(topic_id=topic_id, starts_at=start, minutes=50)
        )
        db.session.commit()

        # 9 minutes break is not enough, 10 minutes is
        assert validate_slot(start + timedelta(minutes=59), 25) is not None
        assert validate_slot(start + timedelta(minutes=60), 25) is None

def test_qa_08_manual_capacity(app, syllabus):
    _, topic_id = syllabus
    day = date.today() + timedelta(days=2)
    start = datetime.combine(day, time(17))

    with app.app_context():
        profile = workspace.active_student().profile
        profile.daily_minutes = 75
        profile.weekend_minutes = 75

        db.session.add(
            StudySession(topic_id=topic_id, starts_at=start, minutes=50)
        )
        db.session.commit()

        assert validate_slot(start + timedelta(minutes=60), 25) is None
        assert validate_slot(start + timedelta(minutes=60), 30) is not None

def test_qa_09_manual_edit_and_remove(app, client, syllabus):
    _, topic_id = syllabus
    start = datetime.combine(date.today() + timedelta(days=3), time(17))

    client.post(
        "/planner/sessions",
        data={
            "topic_id": topic_id,
            "starts_at": start.isoformat(),
            "minutes": 50,
        },
    )

    with app.app_context():
        session_id = workspace.sessions().one().id

    client.post(
        f"/planner/sessions/{session_id}/edit",
        data={
            "topic_id": topic_id,
            "starts_at": (start + timedelta(hours=1)).isoformat(),
            "minutes": 35,
        },
    )

    with app.app_context():
        item = db.session.get(StudySession, session_id)
        assert item.minutes == 35
        assert item.starts_at == start + timedelta(hours=1)

    client.post(f"/planner/sessions/{session_id}/delete")

    with app.app_context():
        assert workspace.sessions().count() == 0

def test_qa_10_session_actual_time_drives_chart(app, client, syllabus):
    _, topic_id = syllabus

    with app.app_context():
        session = StudySession(
            topic_id=topic_id,
            starts_at=datetime.now() + timedelta(days=1),
            minutes=50,
        )
        db.session.add(session)
        db.session.commit()
        session_id = session.id

    client.post(f"/sessions/{session_id}/start")
    client.post(
        f"/sessions/{session_id}/complete",
        data={"actual_minutes": 30, "notes": "Examples"},
    )

    with app.app_context():
        data = dashboard_data()

        assert data["completed_sessions"] == 1
        assert sum(data["week_values"]) == pytest.approx(0.5)
        assert db.session.get(StudySession, session_id).notes == "Examples"

def test_qa_11_topic_completion_updates_progress(app, client, syllabus):
    _, topic_id = syllabus

    client.post(
        f"/topics/{topic_id}/edit",
        data={
            "name": "Derivatives",
            "difficulty": 4,
            "importance": 5,
            "completed": "on",
        },
    )

    with app.app_context():
        assert dashboard_data()["percent"] == 100
        assert rank_topics() == []

def test_qa_12_reminders_are_repeatable(app, syllabus):
    with app.app_context():
        refresh_notifications()
        first_count = Notification.query.count()
        assert first_count >= 2

        refresh_notifications()
        assert Notification.query.count() == first_count

def test_qa_13_remove_subject_removes_related_records(app, client, syllabus):
    subject_id, topic_id = syllabus

    with app.app_context():
        db.session.add(ProgressRecord(topic_id=topic_id, score=70))
        db.session.commit()
        generate(date.today() + timedelta(days=1), 2)

    client.post(f"/subjects/{subject_id}/delete")

    with app.app_context():
        assert Subject.query.count() == 0
        assert Topic.query.count() == 0
        assert Exam.query.count() == 0
        assert StudySession.query.count() == 0
        assert ProgressRecord.query.count() == 0

def test_qa_14_local_assistant_outputs():
    explanation = local_answer("explain", "What is binary search?")
    assert "sorted" in explanation

    summary = local_answer(
        "summarize",
        "A stack stores items. A stack uses a top. "
        "A queue stores items. A queue uses a front.",
    )
    assert summary.startswith("Key points:")
    assert summary.count("•") <= 3

    quiz = local_answer(
        "quiz",
        "A stack stores items in last-in first-out order.",
    )
    assert "____" in quiz
    assert "Answers:" in quiz

def test_qa_15_optional_assistant_failure_falls_back(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "mock-value")

    with patch("openai.OpenAI") as api:
        api.return_value.responses.create.side_effect = RuntimeError("Unavailable")

        result, source = answer("explain", "What is binary search?")

        assert "sorted" in result
        assert source == "Local study tools"

def test_qa_16_workspace_views_follow_selection(app, client, syllabus):
    client.post("/workspaces/create", data={"name": "Second student"})

    with app.app_context():
        second_id = workspace.active_id()

    client.post("/subjects", data={"name": "Physics", "color": "#168775"})
    client.post("/workspaces/close")

    assert client.get("/workspaces").status_code == 200

    client.post("/workspaces/1/open")
    assert b"Calculus" in client.get("/subjects").data

    client.post(f"/workspaces/{second_id}/open")
    assert b"Physics" in client.get("/subjects").data

    with app.app_context():
        assert workspace.topics().count() == 0
        assert rank_topics() == []

def test_qa_17_browser_icon_is_available(client):
    assert b"/static/favicon.svg" in client.get("/").data
    assert b"/static/favicon.svg" in client.get("/workspaces").data

    response = client.get("/static/favicon.svg")
    assert response.status_code == 200
    assert b"<svg" in response.data