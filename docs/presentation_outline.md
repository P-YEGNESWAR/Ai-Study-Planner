# Presentation outline

## Slide 1: Project title
Introduce the AI Study Planner and Personalized Learning Assistant. Show the StudyPilot overview and mention that it supports multiple local workspaces.

## Slide 2: Problem
Describe the difficulty of balancing multiple exams, topics and limited study time. Use an example with two subjects and different deadlines.

## Slide 3: Objectives
List syllabus management, scheduling, progress tracking, recommendations and study assistance.

## Slide 4: Architecture
Show the browser, Flask routes, services, SQLAlchemy and database. Explain where Chart.js and the optional API fit.

## Slide 5: Data design
Show the entity relationship diagram from the report. Explain why exams and progress records have separate tables.

## Slide 6: Planner
Demonstrate setting study capacity, generating a week and editing a session. Explain the 10-minute break and deadline rules.

## Slide 7: Recommendations
Show the priorities page. Explain the four weighted factors and the threshold for using Ridge regression.

## Slide 8: Assistant
Demonstrate a local explanation, a notes summary and a practice quiz. Mention the key terms and related topics from the local NLP. Describe the optional API path and its fallback.

## Slide 9: Analytics
Show weekly hours, subject completion and practice-score trends. Explain how completed session minutes are aggregated.

## Slide 10: Testing and results
Report the 73 passing automated tests. Show the demo holdout comparison and explain that the previous-score baseline performed better on this small sample.

## Slide 11: Limitations
Mention the shared local workspace picker with no login, the limited local glossary and the lack of live MySQL or API testing. Discuss the need for more representative data.

## Slide 12: Conclusion
Summarize the demonstrated workflow and propose calendar integration, exports and a larger evaluation study.