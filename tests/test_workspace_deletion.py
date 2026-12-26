from datetime import date, timedelta

from study_planner import create_app, workspace
from study_planner.models import (
    db,
    Student,
    Profile,
    Subject,
    Topic,
    Exam,
    StudySession,
    StudyPlan,
    ProgressRecord,
    Recommendation,
    Notification,
)
from study_planner.seed import seed_demo
from study_planner.services.planning import generate

def test_confirmation_page_does_not_delete(app, client):
    response = client.get("/workspaces/1/delete")

    assert response.status_code == 200
    assert b"Delete workspace?" in response.data

    with app.app_context():
        assert db.session.get(Student, 1) is not None

def test_delete_workspace_removes_linked_records_and_keeps_others(app, client):
    with app.app_context():
        with db.engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")

        seed_demo()

    client.post(
        "/workspaces/create",
        data={"name": "Second student"},
    )

    with app.app_context():
        second_id = workspace.active_id()

        subject = Subject(
            student_id=second_id,
            name="Physics",
            color="#168775",
        )
        topic = Topic(
            subject=subject,
            name="Motion",
            difficulty=3,
            importance=4,
        )
        db.session.add(topic)
        db.session.commit()
        other_topic_id = topic.id

        db.session.add(
            ProgressRecord(topic_id=topic.id, score=81)
        )
        db.session.add(
            Notification(
                student_id=second_id,
                event_key="example",
                message="Review motion",
            )
        )
        db.session.commit()

        generate(date.today() + timedelta(days=1), 1)

        second_sessions = StudySession.query.filter_by(
            topic_id=other_topic_id
        ).count()
        assert second_sessions > 0

    response = client.post(
        "/workspaces/1/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Workspace and its study records deleted" in response.data

    with app.app_context():
        # first workspace is gone, second one is untouched
        assert db.session.get(Student, 1) is None
        assert db.session.get(Student, second_id) is not None

        assert Subject.query.one().name == "Physics"
        assert Topic.query.one().id == other_topic_id
        assert Exam.query.count() == 0

        remaining = StudySession.query.filter_by(
            topic_id=other_topic_id
        ).count()
        assert remaining == second_sessions

        assert StudyPlan.query.one().student_id == second_id
        assert ProgressRecord.query.one().topic_id == other_topic_id
        assert Recommendation.query.one().topic_id == other_topic_id
        assert Notification.query.one().student_id == second_id
        assert Profile.query.count() == 1

def test_deleting_current_workspace_returns_to_picker(app, client):
    response = client.post(
        "/workspaces/1/delete",
        follow_redirects=True,
    )

    assert b"Choose a workspace" in response.data

    with app.app_context():
        assert workspace.active_id() is None

    client.post(
        "/workspaces/create",
        data={"name": "New student"},
    )
    assert client.get("/").status_code == 200

def test_empty_workspace_list_survives_restart(tmp_path):
    uri = "sqlite:///" + str(tmp_path / "planner.db")
    config = {"TESTING": True, "SQLALCHEMY_DATABASE_URI": uri}

    first_app = create_app(config)
    first_app.test_client().post("/workspaces/1/delete")

    second_app = create_app(config)

    with second_app.app_context():
        assert Student.query.count() == 0
        assert workspace.active_id() is None

        assert seed_demo()
        assert Student.query.count() == 1

    response = second_app.test_client().get("/workspaces")
    assert response.status_code == 200