# AI Study Planner and Personalized Learning Assistant

## Abstract

Students often keep exam dates, syllabus lists and study notes in separate places. StudyPilot brings these activities into one local web workspace. It creates study blocks from available time and topic priorities, records completed sessions and presents progress through charts. A small regression model can estimate future practice scores when enough history exists. A rule-based method handles sparse data. The study assistant offers local text tools and an optional external API integration.

## 1. Introduction

A study plan is useful when it reflects both deadlines and the learner’s available time. This project explores how a web application can maintain a study schedule and provide understandable recommendations. The implemented version supports multiple local student workspaces with a shared selection in the running app.

## 2. Problem statement

A fixed timetable can become outdated when exams move, a student completes a topic or a difficult topic needs more attention. Students also need a practical way to record study time and review their progress.

## 3. Objectives

- Maintain subjects, topics, exam dates and practice scores.
- Generate and edit daily and weekly study blocks.
- Explain how urgency, difficulty, importance and performance affect priorities.
- Record actual study time and notes.
- Present progress and reminders in a responsive interface.
- Provide simple study assistance with and without an external API.

## 4. Existing approach

A notebook or spreadsheet can record subjects and deadlines. Students must then reconcile dates, available hours and session history manually. A calendar can hold study blocks, while practice scores may remain in a separate document. This project combines these records into one workflow.

## 5. Proposed system

The student enters subjects and topics, sets weekday and weekend capacity, and generates a schedule. The planner keeps a break between blocks and checks the daily minute budget. The student can edit future blocks and record actual study time. Analytics summarize completed activity and practice scores.

## 6. Feasibility study

### Technical

Flask and SQLAlchemy provide the application and data layer. SQLite supports a local demonstration, and the MySQL schema supports a separate database installation. Bootstrap and custom CSS provide responsive components. Chart.js renders the charts. NLTK and spaCy support local text processing.

### Economic

The local workflow uses open-source libraries. A machine and optional database server are needed. External API use may incur charges and requires a configured key.

### Operational

The interface follows familiar forms and navigation. A seeded workspace lets a student demonstrate the main screens immediately. The local assistant has a limited set of explanations and works best when supplied with notes.

### Schedule

A suggested semester sequence is data design and basic forms, planner implementation, analytics and recommendations, then testing and documentation. The actual calendar depends on the course schedule.

## 7. Requirements

### Functional

The system manages subjects, exams and topics; generates and edits study blocks; records sessions and scores; shows charts and reminders; and offers explanation, summarization and question generation tools.

### Nonfunctional

The interface should work on desktop and mobile widths. Forms should explain invalid values. The planner should respect capacity and breaks. The default local workflow should work without an external API. The supplied build uses a shared local workspace picker and has no password account system.

### Resources

Python 3.11, a modern browser and the packages in `requirements.txt` are needed. MySQL 8 is optional because the default database is SQLite.

## 8. System architecture

```mermaid
flowchart LR
    B[Browser] --> R[Flask routes]
    R --> S[Planning and priority services]
    R --> A[Analytics and study assistant]
    S --> D[SQLAlchemy]
    A --> D
    R --> D
    D --> DB[(SQLite or MySQL)]
    A -. Optional request .-> API[OpenAI API]
    R --> T[Jinja templates]
    T --> B
```

The browser submits forms to routes. Services calculate schedules and priorities from stored records. Templates render results, while JavaScript handles charts and assistant responses.

## 9. UML diagrams

### Use cases

```mermaid
flowchart LR
    Student((Student)) --> Subjects[Manage subjects and topics]
    Student --> Planner[Generate and edit schedule]
    Student --> Sessions[Track a study session]
    Student --> Analytics[Review analytics]
    Student --> Assistant[Use study assistant]
    Student --> Profile[Set study preferences]
```

### Session sequence

```mermaid
sequenceDiagram
    actor Student
    participant UI as Session page
    participant App as Flask route
    participant DB as Database
    Student->>UI: Start planned session
    UI->>App: Submit start
    App->>DB: Save active status and start time
    App-->>UI: Return session list
    Student->>UI: Enter minutes and notes
    UI->>App: Submit completion
    App->>DB: Save completed session
    App-->>UI: Return updated list
```

### Planning activity

```mermaid
flowchart TD
    A[Read preferences and topics] --> B[Calculate priorities]
    B --> C[Select date and available time]
    C --> D{Capacity and free slot?}
    D -- Yes --> E[Place block and break]
    E --> C
    D -- No --> F{More days?}
    F -- Yes --> C
    F -- No --> G[Save plan]
```

## 10. Database design

```mermaid
erDiagram
    STUDENTS ||--|| PROFILES : has
    STUDENTS ||--o{ SUBJECTS : studies
    STUDENTS ||--o{ STUDY_PLANS : generates
    STUDENTS ||--o{ NOTIFICATIONS : receives
    SUBJECTS ||--o{ TOPICS : contains
    SUBJECTS ||--o{ EXAMS : has
    TOPICS ||--o{ PROGRESS_RECORDS : receives
    TOPICS ||--o{ RECOMMENDATIONS : receives
    TOPICS ||--o{ STUDY_SESSIONS : schedules
    STUDY_PLANS o|--o{ STUDY_SESSIONS : contains
```

Subjects and exams are separate so a subject can have multiple exams. Topic scores are dated records, allowing trends to be displayed. Sessions refer to a topic and optionally a generated plan. Recommendations store snapshots from planning runs. Foreign keys, lookup indexes and range constraints are defined in the models and MySQL schema.

## 11. Implementation

### Application and interface

The application factory initializes Flask and SQLAlchemy. Route handlers render pages and process forms. Jinja templates share the sidebar, top bar and form styles. Bootstrap supplies base components and custom CSS defines the visual system, responsive layout and chart panels.

### Scheduling

The generator ranks unfinished topics and selects blocks of 25 to 50 minutes. It checks existing blocks, inserts a 10-minute break and respects weekday or weekend capacity. Upcoming exam dates act as deadlines. Regeneration replaces future planned sessions within the requested range while retaining active and completed sessions. Manual edits use the same capacity and overlap checks.

### Recommendation method

The final score combines urgency, difficulty, importance and the estimated gap between a score and 100. The weights are 35%, 25%, 20% and 20%. Urgency decreases as days to the next exam increase. A standardized Ridge regression estimates the next practice score when at least 12 records cover 3 topics. With less history, the most recent score or a default of 60 is used. The displayed priority is a planning heuristic and has no measured accuracy of its own.

### Learning assistant

The assistant combines a local concept glossary with spaCy sentence segmentation, NLTK tokenization and TF-IDF analysis. It extracts key terms, selects representative sentences for summaries and ranks related syllabus topics by word and character similarity. Local exercises include answer keys. Optional generative responses use the OpenAI Responses API with an environment-configured model. A failed request falls back to local NLP.

### Analytics and reminders

Pandas aggregates completed study minutes by weekday. Chart.js displays weekly hours and practice-score trends. Subject progress uses completed topics divided by total topics. Reminders are created for near-term exams, sessions and high-priority unfinished topics when relevant pages are opened.

## 12. Testing

The automated suite uses temporary in-memory SQLite databases. It exercises page rendering, subject and topic updates, scores, planning constraints, regeneration, session state changes, reminders, local assistance and mocked API outcomes. Run `python -m pytest -q` from the project directory.

The included run reported **73 passed**, including workspace switching and persistence after restart. The MySQL schema was generated using the SQLAlchemy MySQL dialect. A live MySQL server and live OpenAI API were not tested.

## 13. Results

The fictional demo includes four subjects and fourteen topics. Four topics start completed. Historical study sessions and practice scores populate the dashboard and analytics. The seed command generates a schedule relative to the local date.

A chronological evaluation of the demo’s 16 practice records used 12 for training and 4 for testing. Ridge mean absolute error was 15.91 score points. The previous-score baseline achieved 10.50 points on the same holdout. The model performed worse on this small example. These figures describe the demo only and do not establish general performance.

## 14. Limitations

The build is intended for local use. The workspace selection is shared by the running app and any user can open any workspace. Password login, private accounts and an administrator dashboard are unavailable. The build is not suitable for public hosting. The local glossary is small, reminders appear inside the app, and the scheduler does not know about classes or other commitments beyond the configured study window. The priority model needs substantially more representative data for meaningful evaluation. MySQL and live API behavior remain unverified.

## 15. Future enhancements

Potential product extensions include a calendar of class commitments, richer topic notes, configurable break lengths, exportable study logs and evaluation with a larger longitudinal dataset. A future account-based edition would require a separate implementation and assessment.

## 16. Conclusion

The project demonstrates an end-to-end local study workflow from syllabus entry to scheduling, session tracking and progress review. It exposes the inputs behind recommendations and provides a fallback when data or API access is limited. The demo evaluation shows why model results should be compared with a simple baseline before making performance claims.
