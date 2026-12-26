import pytest

from study_planner import create_app
from study_planner.models import db

@pytest.fixture
def app(monkeypatch):
    # tests should never call the real OpenAI API
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()
