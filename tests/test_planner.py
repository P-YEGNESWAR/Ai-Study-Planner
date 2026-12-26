from datetime import date, datetime, time, timedelta
from unittest.mock import MagicMock, patch

import pytest

from study_planner import create_app, workspace
from study_planner.evaluate import evaluate
from study_planner.models import (
    db,
    Student,
    Subject,
    Topic,
    Exam,
    StudySession,
    ProgressRecord,
    StudyPlan,
    Recommendation,
    Notification,
)
from study_planner.seed import seed_demo
from study_planner.services.priority import rank_topics
from study_planner.services.planning import (
    generate,
    conflicts,
    validate_slot,
    capacity,
)
from study_planner.services.analytics import dashboard_data, refresh_notifications
from study_planner.services.assistant import local_answer, answer

def add_topic():
    subject = Subject(student_id=1, name="Mathematics", color="#3568d4")
    topic = Topic(
        subject=subject,
        name="Derivatives",
        difficulty=4,
        importance=5,
    )
    exam = Exam(
        subject=subject,
        label="Final",
        exam_date=date.today() + timedelta(days=10),
    )

    db.session.add_all([topic, exam])
    db.session.commit()
    return topic

@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/subjects",
        "/planner",
        "/sessions",
        "/analytics",
        "/assistant",
        "/profile",
        "/notifications",
    ],
)
def test_empty_pages_render(client, path):
    assert client.get(path).status_code == 200

def test_subject_topic_exam_and_score(app, client):
    client.post(
        "/subjects",
        data={"name": "Mathematics", "color": "#3568d4"},
    )

    with app.app_context():
        subject_id = Subject.query.one().id

    client.post(
        f"/subjects/{subject_id}/topics",
        data={"name": "Derivatives", "difficulty": 4, "importance": 5},
    )
    client.post(
        f"/subjects/{subject_id}/exams",
        data={"label": "Final", "exam_date": "2030-05-12"},
    )

    with app.app_context():
        topic_id = Topic.query.one().id

    client.post(f"/topics/{topic_id}/progress", data={"score": "72.5"})
    client.post(
        f"/topics/{topic_id}/edit",
        data={
            "name": "Derivatives",
            "difficulty": 3,
            "importance": 5,
            "completed": "on",
        },
    )

    assert client.get(f"/subjects/{subject_id}").status_code == 200

    with app.app_context():
        assert Topic.query.one().completed
        assert Exam.query.one().label == "Final"
        assert ProgressRecord.query.one().score == 72.5

def test_form_validation(client, app):
    response = client.post(
        "/subjects",
        data={"name": "", "color": "#3568d4"},
        follow_redirects=True,
    )
    assert b"required" in response.data

    with app.app_context():
        assert Subject.query.count() == 0

    response = client.post(
        "/profile",
        data={
            "name": "Sam",
            "daily_minutes": 90,
            "weekend_minutes": 120,
            "start_time": "16:30",
        },
        follow_redirects=True,
    )
    assert b"Profile saved" in response.data

    with app.app_context():
        student = db.session.get(Student, 1)
        assert student.profile.daily_minutes == 90

def test_rule_and_model_paths(app):
    with app.app_context():
        topic = add_topic()
        assert rank_topics()[0]["method"] == "Rule-based"

        # add enough scores for the model to kick in
        for i in range(12):
            if i in (4, 8):
                topic = Topic(
                    subject=topic.subject,
                    name=f"Topic {i}",
                    difficulty=3,
                    importance=4,
                )
                db.session.add(topic)
                db.session.flush()

            db.session.add(
                ProgressRecord(topic_id=topic.id, score=60 + i)
            )

        db.session.commit()

        assert all(
            item["method"] == "Ridge regression"
            for item in rank_topics()
        )

def test_generation_capacity_breaks_and_regeneration(app):
    with app.app_context():
        add_topic()
        first_day = date.today() + timedelta(days=1)

        count = generate(first_day, 7)
        assert count > 0

        sessions = StudySession.query.order_by(
            StudySession.starts_at
        ).all()

        for index, session in enumerate(sessions):
            earlier = sessions[:index]
            assert not conflicts(
                session.starts_at, session.minutes, earlier
            )

        profile = db.session.get(Student, 1).profile

        for day in {s.starts_at.date() for s in sessions}:
            planned = sum(
                s.minutes for s in sessions if s.starts_at.date() == day
            )
            assert planned <= capacity(day, profile)

        sessions[0].status = "completed"
        sessions[0].actual_minutes = 30
        db.session.commit()

        generate(first_day, 7)

        completed = StudySession.query.filter_by(status="completed")
        assert completed.count() == 1
        assert StudyPlan.query.count() == 2
        assert Recommendation.query.count() >= 2

def test_manual_slot_and_tracking(app, client):
    with app.app_context():
        topic_id = add_topic().id

    start = datetime.combine(date.today() + timedelta(days=2), time(17))
    data = {
        "topic_id": topic_id,
        "starts_at": start.isoformat(timespec="minutes"),
        "minutes": 50,
    }

    response = client.post("/planner/sessions", data=data)
    assert response.status_code == 302

    # same slot again should not create a second session
    client.post("/planner/sessions", data=data)

    with app.app_context():
        session_id = StudySession.query.one().id
        assert validate_slot(start + timedelta(minutes=55), 25)

    client.post(f"/sessions/{session_id}/start")
    client.post(
        f"/sessions/{session_id}/complete",
        data={"actual_minutes": 42, "notes": "Worked examples"},
    )

    with app.app_context():
        session = db.session.get(StudySession, session_id)
        assert session.status == "completed"
        assert session.actual_minutes == 42
        assert session.notes == "Worked examples"

def test_demo_analytics_and_reminders(app, client):
    with app.app_context():
        assert seed_demo()
        assert not seed_demo()

        data = dashboard_data()
        assert data["total"] == 14
        assert data["completed"] == 4

        refresh_notifications()
        count = Notification.query.count()

        refresh_notifications()
        assert Notification.query.count() == count

    assert client.get("/").status_code == 200

    client.post("/notifications/read")

    with app.app_context():
        unread = Notification.query.filter_by(read_at=None)
        assert unread.count() == 0

def test_local_assistant(client):
    response = client.post(
        "/assistant/ask",
        data={"mode": "explain", "text": "What is binary search?"},
    )
    assert response.status_code == 200
    assert "sorted" in response.json["answer"]

    summary, source = answer(
        "summarize",
        "Cells contain DNA. DNA stores genetic information.",
    )
    assert "Key points" in summary
    assert source == "Local study tools"

    quiz = local_answer("quiz", "A stack uses last in first out.")
    assert "Answers:" in quiz

    bad = client.post(
        "/assistant/ask",
        data={"mode": "other", "text": "hello"},
    )
    assert bad.status_code == 400

def test_remove_subject_records(app, client):
    with app.app_context():
        topic = add_topic()
        subject_id = topic.subject_id

        db.session.add(ProgressRecord(topic_id=topic.id, score=80))
        db.session.commit()

    client.post(f"/subjects/{subject_id}/delete")

    with app.app_context():
        assert not Subject.query.first()
        assert not Topic.query.first()
        assert not ProgressRecord.query.first()

def test_api_response_and_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-value")

    result = MagicMock()
    result.output_text = "A short explanation."

    with patch("openai.OpenAI") as api:
        create = api.return_value.responses.create
        create.return_value = result

        assert answer("explain", "Explain a concept") == (
            "A short explanation.",
            "OpenAI",
        )

        create.side_effect = RuntimeError("Unavailable")
        response, source = answer("explain", "What is binary search?")

        assert "sorted" in response
        assert source == "Local study tools"

def test_priorities_and_evaluation(app, client):
    with app.app_context():
        assert evaluate()["status"].startswith("Need")

        seed_demo()
        result = evaluate()

        assert result["train_records"] > 0
        assert result["test_records"] > 0
        assert result["ridge_mae"] >= 0

    assert client.get("/priorities").status_code == 200

def test_local_workspaces_switch_study_views(app, client):
    client.post(
        "/subjects",
        data={"name": "Mathematics", "color": "#3568d4"},
    )
    client.post(
        "/workspaces/create",
        data={"name": "Meera"},
        follow_redirects=True,
    )

    with app.app_context():
        second_id = workspace.active_id()
        assert second_id != 1
        assert workspace.subjects().count() == 0

    client.post(
        "/subjects",
        data={"name": "Physics", "color": "#168775"},
    )

    with app.app_context():
        subject_id = workspace.subjects().one().id

    client.post(
        f"/subjects/{subject_id}/topics",
        data={"name": "Motion", "difficulty": 4, "importance": 4},
    )
    client.post(
        "/planner/generate",
        data={
            "first_day": str(date.today() + timedelta(days=1)),
            "days": 2,
        },
    )

    with app.app_context():
        assert workspace.sessions().count() > 0
        assert len(rank_topics()) == 1
        assert dashboard_data()["total"] == 1

    client.post("/workspaces/close")
    assert client.get("/workspaces").status_code == 200
    assert client.get("/").status_code == 302

    client.post("/workspaces/1/open")

    with app.app_context():
        assert workspace.subjects().one().name == "Mathematics"
        assert workspace.sessions().count() == 0

    client.post(f"/workspaces/{second_id}/open")

    with app.app_context():
        assert workspace.subjects().one().name == "Physics"
        assert workspace.sessions().count() > 0

def test_local_workspaces_persist_on_restart(tmp_path):
    uri = "sqlite:///" + str(tmp_path / "workspaces.db")
    config = {"TESTING": True, "SQLALCHEMY_DATABASE_URI": uri}

    first_app = create_app(config)
    client = first_app.test_client()
    client.post("/workspaces/create", data={"name": "Ravi"})

    with first_app.app_context():
        workspace_id = workspace.active_id()

    client.post(
        "/subjects",
        data={"name": "Statistics", "color": "#7857c7"},
    )

    # simulate restarting the app
    second_app = create_app(config)
    second_app.test_client().post(f"/workspaces/{workspace_id}/open")

    with second_app.app_context():
        assert workspace.active_student().name == "Ravi"
        assert workspace.subjects().one().name == "Statistics"