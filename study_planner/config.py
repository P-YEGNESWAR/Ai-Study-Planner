import os
from pathlib import Path

def settings(instance_path):
    database_file = Path(instance_path) / "study.db"

    return {
        # use DATABASE_URL if it's set, otherwise a local sqlite file
        "SQLALCHEMY_DATABASE_URI": (
            os.getenv("DATABASE_URL", "sqlite:///" + str(database_file))
            .replace("postgres://", "postgresql+psycopg://", 1)
            .replace("postgresql://", "postgresql+psycopg://", 1)
        ),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "AUTO_INIT": True,
        "ACTIVE_STUDENT_ID": 1,
        "SECRET_KEY": os.getenv("SECRET_KEY", "dev-change-me"),
        "MAIL_USERNAME": os.getenv("MAIL_USERNAME"),
        "MAIL_PASSWORD": os.getenv("MAIL_PASSWORD"),
        "MAIL_FROM": os.getenv("MAIL_FROM") or os.getenv("MAIL_USERNAME"),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.getenv("FLASK_ENV") == "production",
    }