"""Regression checks for the issues found during browser QA."""

from datetime import date, datetime, time, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest

from study_planner import workspace
from study_planner.models import db, Subject, Topic
from study_planner.services.assistant import local_answer

@pytest.fixture
def django_topic(app):
    with app.app_context():
        subject = Subject(
            student_id=workspace.active_id(),
            name="Django",
        )
        topic = Topic(
            subject=subject,
            name="Models and database migrations",
        )

        db.session.add(topic)
        db.session.commit()
        return topic.id

def count_questions(result):
    questions = result.split("Answers:")[0]
    return sum(
        line[:1].isdigit() for line in questions.splitlines()
    )

def week_of(day):
    monday = day - timedelta(days=day.weekday())
    return monday.isoformat()

def add_session(client, topic_id, start):
    return client.post(
        "/planner/sessions",
        data={
            "topic_id": topic_id,
            "starts_at": start.isoformat(),
            "minutes": 30,
        },
    )

def test_assistant_explains_selected_django_topic(client, django_topic):
    response = client.post(
        "/assistant/ask",
        data={
            "mode": "explain",
            "text": "Explain this topic.",
            "topic_id": django_topic,
        },
    )

    assert "Django model" in response.json["answer"]

def test_summary_keeps_selected_tool():
    result = local_answer(
        "summarize",
        "Teachers can give students practice questions. "
        "Students review their answers.",
    )

    assert result.startswith("Key points:")

def test_requested_eight_questions():
    result = local_answer(
        "quiz",
        "Give me 8 practice questions on Django models.",
    )

    assert count_questions(result) == 8

def test_quiz_selection_is_respected():
    result = local_answer("quiz", "What is Django MVT architecture?")

    assert result.startswith("Practice questions:")

def test_adding_session_returns_to_its_week(client, django_topic):
    day = date.today() + timedelta(days=14)
    start = datetime.combine(day, time(17))

    response = add_session(client, django_topic, start)

    query = parse_qs(urlsplit(response.location).query)
    assert query.get("week") == [week_of(day)]

def test_editing_session_returns_to_its_week(app, client, django_topic):
    day = date.today() + timedelta(days=14)
    start = datetime.combine(day, time(17))

    add_session(client, django_topic, start)

    with app.app_context():
        session_id = workspace.sessions().one().id

    response = client.post(
        f"/planner/sessions/{session_id}/edit",
        data={
            "topic_id": django_topic,
            "starts_at": start.isoformat(),
            "minutes": 35,
        },
    )

    query = parse_qs(urlsplit(response.location).query)
    assert query.get("week") == [week_of(day)]

@pytest.mark.parametrize(
    "topic",
    [
        "Django MVT",
        "Django models",
        "Django templates",
        "Django URL routing",
        "Django forms",
    ],
)
def test_django_banks_support_ten_questions(topic):
    result = local_answer(
        "quiz",
        f"Give me 10 practice questions on {topic}.",
    )

    assert count_questions(result) == 10

def test_quiz_can_use_notes_containing_question_words():
    result = local_answer(
        "quiz",
        "Teachers can give students practice questions. "
        "Feedback helps students learn.",
    )

    assert result.startswith("Fill in the blanks:")

def test_removing_session_returns_to_its_week(app, client, django_topic):
    day = date.today() + timedelta(days=14)
    start = datetime.combine(day, time(17))

    add_session(client, django_topic, start)

    with app.app_context():
        session_id = workspace.sessions().one().id

    response = client.post(f"/planner/sessions/{session_id}/delete")

    query = parse_qs(urlsplit(response.location).query)
    assert query.get("week") == [week_of(day)]