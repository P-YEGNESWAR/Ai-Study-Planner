# Functional QA report

## Outcome

The automated functional suite passed **73 of 73** cases. A local browser check covered the overview, mobile navigation, workspace picker, planner form and analytics charts. One minor issue was found and corrected.

## Environment

- macOS, Apple Silicon
- Python 3.11.16, Flask 3.1.3, SQLAlchemy 2.1.10
- SQLite for automated tests and the temporary browser preview
- pytest 9.2.0 and Node.js 26.13.1 for JavaScript syntax checking
- Browser check on the in-app browser's default narrow viewport
- Run date 26 December 2026

## Results

| Area | Method | Result |
| --- | --- | --- |
| Page rendering and forms | Flask test client | Pass |
| Local workspace creation, selection and restart persistence | Automated | Pass |
| Workspace deletion, confirmation and retained records | Automated and browser dialog | Pass |
| Subjects, topics, exams and practice scores | Automated | Pass |
| Input ranges and feedback | Automated boundary cases | Pass |
| Scheduling, breaks, capacity and exam dates | Automated | Pass |
| Editing, removing and regenerating sessions | Automated | Pass |
| Session completion and weekly chart values | Automated | Pass |
| Priorities and reminder deduplication | Automated | Pass |
| Local explanations, summaries and quizzes | Automated | Pass |
| Optional assistant response and fallback | Mocked API | Pass |
| Mobile navigation, planner controls and rendered charts | Browser observation | Pass |
| JavaScript syntax and Python compilation | Command line | Pass |

Parameterized boundary inputs count as separate cases. The machine-readable run is in `qa_results.xml`.

## Defect record

| ID | Severity | Observation | Resolution |
| --- | --- | --- | --- |
| QA-001 | Low | The browser requested a missing favicon and received a 404. | Added the StudyPilot SVG icon and linked it from both page layouts. The new automated test confirms the link and icon response. |
| QA-002 | Low | Adding, editing or removing a session in a future week returns the planner to the current week. | Fixed. The planner now returns to the week containing the saved session. |

Browser verification of the icon after the change was not performed.

## Reproduce

From the project directory, with the project environment activated

```bash
python -m pytest -q
node --check study_planner/static/js/app.js
python -m compileall -q study_planner tests database