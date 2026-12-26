# StudyPilot functional QA report

## Fix verification

All four reported issue groups have been corrected in the project. The regression checks now pass, including the six previously expected failures. The complete automated suite passed with 73 tests on 26 December 2026.

- Selected topic context now includes its subject.
- Summarize and Practice selections are respected. Explicit quiz requests in the default Explain tool remain supported.
- Each local Django topic bank now contains 10 questions. Other local material may still be limited, with a message when a requested count cannot be met.
- Adding, editing or removing a session returns to the relevant week.

The browser screenshots below show the original QA run before these fixes. The fix verification used automated tests.

## Original QA run

## Result

The live overview, nine other pages and all 32 subject detail pages rendered in Chrome. Interactive changes were exercised against a separate copy of the database on a temporary local server. The automated suite finished with 54 passed and 6 expected failures. The six checks document four user-facing issue groups below. Application behavior was left unchanged during this QA pass.

## Coverage

| Area | Checks performed | Result |
| --- | --- | --- |
| Overview | Navigation, metrics, schedule and priority links | Rendered |
| Subjects | All 32 detail pages, create and rename subject, add and complete topic, record score, add exam | Passed on test copy |
| Planner | Week view, manual add and edit, generation, capacity and break regression checks | Saved successfully. Week navigation after add/edit needs work |
| Sessions | Start, elapsed-time control, completion and saved notes; active-session guard | Passed on test copy |
| Analytics | Weekly chart, topic progress and completed-session totals | Rendered and updated |
| Study assistant | Django explanation, five model questions, selected context, summary and requested question count | Issues below |
| Reminders | Mark all read, unread badge and repeatability checks | Passed on test copy |
| Profile | Save name, weekday/weekend minutes and start time | Persisted on test copy |
| Workspaces | Create, close, reopen, cancel deletion and confirm deletion | Passed on test copy |
| Priorities | Recommendation page and rule/model regression checks | Passed |

Existing automated tests also exercise form validation, score boundaries, deletion, session scheduling constraints, workspace persistence and mocked optional AI responses.

## Findings

### QA-01 · Selected topic context is lost · Medium · Fixed

1. Open Study assistant and select Django · Models and database migrations.
2. Choose Explain a topic and enter “Explain this topic.”
3. The local assistant lists unrelated supported topics. It should explain Django models using the selected context.

The route sends only the topic name in `study_planner/routes.py:411-413`. The local matcher requires a Django or MVT marker in `study_planner/services/tutor_content.py:83-89`. Pass the subject alongside the topic and use it when resolving the selected context.

### QA-02 · Selected tool can be overridden · Medium · Fixed

1. Choose Summarize notes.
2. Enter “Teachers can give students practice questions. Students review their answers. Feedback helps them learn.”
3. The assistant responds with a request for practice material. It should summarize the notes.

The intent detection in `study_planner/services/assistant.py:42-51` runs before the selected tool at lines 63-67. It also converts a question entered in Practice questions mode into an explanation. Preserve explicit tool selections and define when free-text intent detection is appropriate.

### QA-03 · Requested quiz size is silently truncated · Low · Fixed

1. Enter “Give me 8 practice questions on Django models.”
2. The local assistant returns five questions without explaining the limit.

The bank and slicing at `study_planner/services/assistant.py:73-77` use only the available five entries in `study_planner/services/tutor_content.py`. Expand the bank or clearly state the available count.

### QA-04 · Planner loses the selected week after saving · Medium · Fixed

1. Add a session in a future week or edit a session in that week.
2. The success notice appears, but the planner opens the current week. The saved session is out of view.

The redirects at `study_planner/routes.py:325` and `:343` omit the destination week. Return to the week containing the saved start date.

## Evidence and repeatability

- [Analytics after an isolated session completion](qa-evidence/analytics.jpg)
- [Summary issue in the isolated browser before the fix](qa-evidence/assistant-summary-issue.jpg)
- Regression tests are in `tests/test_qa_findings.py`. Run `python3 -m pytest -q` to verify the fixes.

## Limits

The browser pass used Chrome on one viewport. The optional external AI service was mocked in tests and was not contacted. No load testing or exhaustive device testing was performed. Live page visits can refresh reminders automatically. No forms were submitted to the live workspace during this pass.
