from datetime import date

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..models import ProgressRecord, Topic
from ..workspace import records as workspace_records
from ..workspace import topics as workspace_topics

def days_left(topic, on):
    upcoming = []
    for exam in topic.subject.exams:
        if exam.exam_date >= on:
            upcoming.append(exam.exam_date)

    if not upcoming:
        return None
    return (min(upcoming) - on).days

def features(topic, on, previous):
    days = days_left(topic, on)

    # cap it at 90, anything further away is basically "not urgent"
    if days is None:
        days = 90
    else:
        days = min(days, 90)

    return [
        topic.difficulty,
        topic.importance,
        days,
        previous,
    ]

def rank_topics(on=None):
    # Ranks unfinished topics. If there are enough past scores,
    # a small Ridge model estimates the next score for each topic.
    if on is None:
        on = date.today()

    topics = workspace_topics().order_by(Topic.id).all()
    records = (
        workspace_records()
        .order_by(ProgressRecord.recorded_at, ProgressRecord.id)
        .all()
    )

    previous_score = {}
    inputs = []
    scores = []
    observed_topics = set()

    for record in records:
        prior = previous_score.get(record.topic_id, 60.0)

        inputs.append(
            features(record.topic, record.recorded_at.date(), prior)
        )
        scores.append(record.score)
        observed_topics.add(record.topic_id)

        previous_score[record.topic_id] = record.score

    model = None
    if len(inputs) >= 12 and len(observed_topics) >= 3:
        model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        model.fit(
            np.asarray(inputs, dtype=float),
            np.asarray(scores, dtype=float),
        )

    results = []

    for topic in topics:
        if topic.completed:
            continue

        days = days_left(topic, on)
        if days is None:
            urgency = 0.10
        else:
            urgency = 1 / (1 + days / 7)

        prior = previous_score.get(topic.id, 60.0)

        if model is not None:
            prediction = model.predict([features(topic, on, prior)])[0]
            estimate = float(np.clip(prediction, 0, 100))
            method = "Ridge regression"
        else:
            estimate = prior
            method = "Rule-based"

        priority = 100 * (
            0.35 * urgency
            + 0.25 * topic.difficulty / 5
            + 0.20 * topic.importance / 5
            + 0.20 * (1 - estimate / 100)
        )

        if days is None:
            deadline = "No upcoming exam"
        elif days == 1:
            deadline = "Exam in 1 day"
        else:
            deadline = "Exam in " + str(days) + " days"

        explanation = (
            deadline
            + ", difficulty " + str(topic.difficulty) + "/5"
            + ", importance " + str(topic.importance) + "/5"
            + ", estimated score " + format(estimate, ".0f") + "%."
        )

        results.append({
            "topic": topic,
            "priority": round(priority, 1),
            "method": method,
            "explanation": explanation,
        })

    results.sort(key=lambda item: (-item["priority"], item["topic"].id))
    return results