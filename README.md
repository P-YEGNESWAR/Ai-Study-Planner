# AI Study Planner and Personalized Learning Assistant

StudyPilot is a local Flask study workspace for organizing a syllabus, building a timetable, tracking study sessions and reviewing progress. The interface uses Bootstrap 5, custom CSS and Chart.js.

## Architecture

The Flask application factory initializes SQLAlchemy and registers the page routes. Routes call services for scheduling, topic ranking, analytics and study assistance. Templates render the workspace and JavaScript draws charts and submits assistant requests. SQLite is the default for a quick demonstration. MySQL is available through the database URL.

This implementation supports **multiple local workspaces**. Each workspace has its own stored subjects, study records and preferences. The running app has one shared workspace selection. Anyone using it can choose any workspace. Password login, private accounts and an administrator dashboard are unavailable. Do not use this build for public hosting. The optional API integration has been tested with a mock, and MySQL has been checked through SQL generation only.

## Project structure

```text
AI-Study-Planner/
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
├── .vscode/
│   ├── launch.json
│   └── settings.json
├── README.md
├── study_planner/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── routes.py
│   ├── workspace.py
│   ├── seed.py
│   ├── evaluate.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── planning.py
│   │   ├── priority.py
│   │   ├── analytics.py
│   │   ├── assistant.py
│   │   ├── nlp.py
│   │   ├── tutor_content.py
│   │   └── workspaces.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── macros.html
│   │   ├── icons.html
│   │   ├── hero.html
│   │   ├── dashboard.html
│   │   ├── subjects.html
│   │   ├── subject.html
│   │   ├── planner.html
│   │   ├── sessions.html
│   │   ├── analytics.html
│   │   ├── assistant.html
│   │   ├── priorities.html
│   │   ├── profile.html
│   │   ├── workspaces.html
│   │   ├── delete_workspace.html
│   │   └── notifications.html
│   └── static/
│       ├── favicon.svg
│       ├── css/app.css
│       ├── js/app.js
│       ├── js/workspaces.js
│       └── vendor/
│           ├── bootstrap.min.css
│           ├── bootstrap-LICENSE.txt
│           ├── chart.umd.js
│           └── chart-LICENSE.md
├── database/
│   ├── export_schema.py
│   ├── schema.sql
│   └── seed.sql
├── tests/
│   ├── conftest.py
│   ├── test_planner.py
│   ├── test_functional_qa.py
│   ├── test_assistant_examples.py
│   ├── test_nlp_and_generation.py
│   ├── test_qa_findings.py
│   └── test_workspace_deletion.py
├── notebooks/
│   └── topic_priority_experiment.ipynb
└── docs/
    ├── project_report.md
    ├── presentation_outline.md
    ├── viva_questions.md
    ├── qa_report.md
    └── functional-qa-2026-12-26.md
```

## Database design

| Table | Purpose |
| --- | --- |
| students | Local workspace identity |
| profiles | One set of study preferences per student |
| subjects | Subjects belonging to the workspace |
| topics | Syllabus topics, difficulty, importance and completion |
| exams | Exam dates for each subject |
| study_plans | Generated planning runs |
| study_sessions | Planned, active and completed study blocks |
| progress_records | Dated practice scores for topics |
| recommendations | Priority snapshots saved during generation |
| notifications | In-app reminders and read status |

Foreign keys link the tables. Dates and references used for lookups have indexes. The MySQL schema is in `database/schema.sql`. The ORM definitions are the source of truth.

## Installation

Use Python 3.11 or newer. From the project directory, create an environment and install the dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m flask --app run seed-demo
python run.py
```

Open `http://127.0.0.1:5000`. The demo command adds a fictional student, subjects, exams, scores and study sessions to an empty workspace. It leaves an existing workspace with subjects unchanged. Without the seed command, the app starts with an empty workspace. The SQLite file is created under `instance/`.

For Windows, activate the environment with `.venv\Scripts\Activate.ps1` and copy the example file with `Copy-Item .env.example .env`.

## MySQL setup

For a fresh MySQL 8 database, create a database using your existing MySQL account.

```sql
CREATE DATABASE study_planner CHARACTER SET utf8mb4;
```

Set `DATABASE_URL` in `.env` to your connection URL, replacing the example values with your own.

```text
DATABASE_URL=mysql+pymysql://student:your_password@127.0.0.1:3306/study_planner?charset=utf8mb4
```

Choose one setup path. The app creates missing tables on startup, so you can run `python -m flask --app run seed-demo` to create and populate them. For SQL-based setup, import the schema and optional seed into the fresh database before starting the app.

```bash
mysql -u student -p study_planner < database/schema.sql
mysql -u student -p study_planner < database/seed.sql
python run.py
```

To regenerate the schema from the models, run `python database/export_schema.py`. Existing databases are not automatically migrated when models change.

## Using the workspace

1. Choose **Switch workspace** in the sidebar to create or open a local profile. Use **Close workspace** to return to the picker. Select **Delete** beside a workspace and confirm to permanently remove the workspace, its profile and its study records. Other workspaces are not affected. The app opens the first workspace on restart.
2. Open Subjects to add a subject, its topics and exam dates. Expand a topic to mark it complete or record a practice score. Set study minutes and a start time in Profile & preferences.
3. Open Study planner, select a start date and generate up to 14 days. Expand a planned session to edit or remove it. Generation replaces future planned sessions in the selected range and retains active and completed sessions.
4. Open Study sessions to start a block, then enter actual minutes and notes when it is complete.
5. Review Analytics, Topic priorities and Reminders. Reminders are generated in the app when the overview or reminder inbox is opened.

## Planning and recommendations

The planner uses exam urgency, difficulty, importance and an estimated performance gap. It places 25 to 50 minute blocks with 10-minute breaks, checks daily capacity and avoids overlapping sessions. Topics with an upcoming exam are scheduled before the exam date. Subjects without an upcoming exam can be scheduled without a deadline.

With at least 12 practice records across 3 topics, a standardized Ridge regression estimates a future score from difficulty, importance, days to exam and the previous score. With less data, the latest score is used directly, with 60% as the default. The final priority is a weighted combination of urgency (35%), difficulty (25%), importance (20%) and performance gap (20%). The priorities page shows the factors and method for each topic.

To open the experiment notebook, install Jupyter with `python -m pip install notebook` and run `jupyter notebook notebooks/topic_priority_experiment.ipynb`.

Run `python -m study_planner.evaluate` for a chronological holdout comparison against the previous-score baseline. The notebook demonstrates the experiment. The demonstration dataset is small and fictional, so its metrics do not establish real-world accuracy.

## Study assistant

Local NLP uses spaCy sentence segmentation, NLTK tokenization and TF-IDF. It selects representative sentences for summaries, extracts key terms and ranks related syllabus topics using word and character similarity. Select a suggested topic to use it as context for your next question. Local Django explanations and quizzes work without an API key. Other topics may require pasted notes or generative AI.

To enable optional generative AI, set `OPENAI_API_KEY` in a local `.env` file and optionally set `OPENAI_MODEL`. Restart the app and select **Use generative AI** in Study assistant. When selected, the question or notes and chosen topic are sent to OpenAI. API usage may incur charges. Uncheck the option to stay local.

The integration uses the OpenAI Responses API and falls back to local NLP if the request fails. Live API access was not tested. Automated tests mock the API responses.

## Tests

```bash
python -m pytest -q
```

The included suite covers page rendering, subject and topic workflows, scheduling, session tracking, priorities, reminders, workspace switching and deletion, and the assistant. API success and failure are tested with a mock. Tests use SQLite. The latest run passed 73 tests.

## Troubleshooting

- **Module not found:** activate the project environment and reinstall `requirements.txt`.
- **Database connection fails:** check that the selected MySQL database is running and that the URL names the intended database and account.
- **No sessions generated:** check for unfinished topics, upcoming exam dates, available capacity and the selected start date.
- **Assistant gives a limited answer:** the local tool supports a small glossary. Paste notes for summarization or practice questions.
- **Charts are empty:** complete a session or record a practice score, then open Analytics. Browser JavaScript must be enabled.

## Project materials

See `docs/project_report.md` for the report, `docs/presentation_outline.md` for a slide plan and `docs/viva_questions.md` for practice answers. The report records the actual test scope and limitations.

## File guide

| File | Role |
| --- | --- |
| `run.py` | Starts the local application |
| `study_planner/__init__.py` | Creates the Flask app and registers routes |
| `study_planner/config.py` | Selects application settings and database URL |
| `study_planner/models.py` | Defines tables and relationships |
| `study_planner/routes.py` | Handles pages, forms and assistant requests |
| `study_planner/workspace.py` | Selects study records for the current local workspace |
| `study_planner/seed.py` | Creates the demonstration workspace |
| `study_planner/services/planning.py` | Places and checks study blocks |
| `study_planner/services/priority.py` | Fits the score estimator and ranks topics |
| `study_planner/services/analytics.py` | Aggregates study data and creates reminders |
| `study_planner/services/assistant.py` | Implements local text tools and optional API responses |
| `study_planner/services/nlp.py` | Extracts key terms, summaries and related topics |
| `study_planner/services/tutor_content.py` | Holds the built-in explanations and question banks |
| `study_planner/services/workspaces.py` | Removes a workspace and its linked records |
| `study_planner/evaluate.py` | Compares a chronological holdout with a baseline |
| `study_planner/templates/` | Contains shared layouts and page templates |
| `study_planner/static/css/app.css` | Defines the interface and responsive layout |
| `study_planner/static/js/app.js` | Draws charts and handles interactive controls |
| `database/export_schema.py` | Regenerates the MySQL DDL |
| `tests/` | Exercises the application workflows and QA scenarios |

## Development

Open the project folder in VS Code and select the project's Python environment. The included launch configuration starts `run.py`. The source can be tracked with Git from the project directory.

## Functional QA

See [the QA report](docs/qa_report.md) for results, scope and the recorded defects. The latest automated run passed 73 cases.

## Updating an existing local copy

Stop the running app before switching to the updated project. To retain a SQLite workspace, keep the existing `instance/study.db` with the updated project. For MySQL, retain the existing database connection in `.env`. Note that `instance/study.db` contains personal study data, so do not share it. Environment files should not be shared either.# Ai-Study-Planner

