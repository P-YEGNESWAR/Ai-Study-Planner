# Checks how good the score prediction is.
# Old records are used for training, the newest ones for testing.

import json

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import workspace
from .models import ProgressRecord
from .services.priority import features

def evaluate():
    records = (
        workspace.records()
        .order_by(ProgressRecord.recorded_at, ProgressRecord.id)
        .all()
    )

    topic_ids = {record.topic_id for record in records}
    if len(records) < 12 or len(topic_ids) < 3:
        return {"status": "Need at least 12 records across 3 topics."}

    previous_score = {}
    inputs = []
    actual_scores = []
    baseline_scores = []

    for record in records:
        # first attempt on a topic has no previous score, assume 60
        prior = previous_score.get(record.topic_id, 60.0)

        inputs.append(
            features(record.topic, record.recorded_at.date(), prior)
        )
        actual_scores.append(record.score)
        baseline_scores.append(prior)

        previous_score[record.topic_id] = record.score

    # train on the first 75%, test on the rest
    cut = max(1, int(len(actual_scores) * 0.75))

    model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    model.fit(
        np.asarray(inputs[:cut]),
        np.asarray(actual_scores[:cut]),
    )

    predictions = model.predict(np.asarray(inputs[cut:]))
    predictions = np.clip(predictions, 0, 100)

    ridge_error = mean_absolute_error(actual_scores[cut:], predictions)
    baseline_error = mean_absolute_error(
        actual_scores[cut:],
        baseline_scores[cut:],
    )

    return {
        "status": "Chronological holdout",
        "train_records": cut,
        "test_records": len(actual_scores) - cut,
        "ridge_mae": round(float(ridge_error), 2),
        "previous_score_mae": round(float(baseline_error), 2),
    }

if __name__ == "__main__":
    from . import create_app

    app = create_app()
    with app.app_context():
        print(json.dumps(evaluate(), indent=2))