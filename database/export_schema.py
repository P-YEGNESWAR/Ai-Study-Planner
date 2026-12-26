"""Export the ORM table definitions as MySQL DDL."""
from pathlib import Path
import sys
from sqlalchemy import create_mock_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from study_planner.models import db

statements = []


def capture(sql, *args, **kwargs):
    statements.append(str(sql.compile(dialect=engine.dialect)).strip() + ";")


engine = create_mock_engine("mysql+pymysql://", capture)
db.metadata.create_all(engine, checkfirst=False)
path = Path(__file__).with_name("schema.sql")
path.write_text("-- Generated from study_planner/models.py. Select an empty MySQL 8 database first.\n\n" +
                "\n\n".join(statements) + "\n", encoding="utf-8")
print(path)
