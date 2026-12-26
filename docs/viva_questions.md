# Viva questions and answers

**1. What problem does the project solve?**

It brings syllabus management, exam dates, study scheduling and progress review into one local workspace.

**2. Why use Flask?**

Flask provides routing and template rendering with a small application structure. The project separates routes from planning and analysis services.

**3. What does SQLAlchemy do?**

It maps Python model classes to relational tables and provides queries and persistence operations.

**4. Why have a separate exams table?**

One subject can have several exams. Separate records avoid repeating subject details for every exam.

**5. How does the scheduler choose a topic?**

It ranks unfinished topics using urgency, difficulty, importance and estimated performance gap. It reduces the effective rank of topics already scheduled to spread study blocks across topics.

**6. How are overlapping sessions avoided?**

The planner checks each candidate interval against existing sessions and leaves a 10-minute gap. It also checks the daily minute budget.

**7. What is the machine-learning component?**

A Ridge regression model estimates a future practice score from topic difficulty, importance, days to exam and the previous score. It is fitted when enough records are available.

**8. What happens with little training data?**

The planner uses the most recent score directly, or 60% if there is no score. The priorities page identifies this as rule-based.

**9. What is the difference between a priority score and a predicted score?**

The predicted score estimates a practice result. The priority combines the performance gap with urgency, difficulty and importance to order study topics.

**10. How was the model evaluated?**

The experiment used the earliest 75% of demo records for training and the latest 25% for testing. It compared mean absolute error with the previous-score baseline.

**11. What did the demo evaluation show?**

Ridge error was 15.91 score points and the baseline error was 10.50. The example was small and fictional, so it does not establish general performance.

**12. How does the local assistant summarize notes?**

It uses spaCy to split the text into sentences, NLTK tokenization and TF-IDF to find key terms, then selects up to three representative sentences in their original order. It also suggests related syllabus topics.

**13. How does the quiz tool work?**

For topics in the built-in question banks, such as Django, it returns practice questions with answers. For pasted notes, it creates fill-in-the-blank questions from the key terms.

**14. What happens when the optional API is unavailable?**

The assistant returns a local explanation, summary or practice exercise.

**15. Why use Chart.js?**

It draws the weekly study-hours and practice-score charts from data prepared by Flask.

**16. How is subject progress calculated?**

It is the number of completed topics divided by the total number of topics, expressed as a percentage.

**17. What is the difference between planned and actual minutes?**

Planned minutes reserve time in the timetable. Actual minutes are entered when a session is completed and are used in the activity chart.

**18. How do multiple workspaces work?**

Each workspace is a student record with its own profile, subjects and study records. The running app keeps one selected workspace, and every query is filtered to that student. Deleting a workspace removes its linked records and leaves the others untouched.

**19. What was tested?**

73 automated tests cover page rendering, subject workflows, scheduling, tracking, reminders, priorities, workspace switching and deletion, and local and mocked assistant responses using SQLite.

**20. What are the main limitations?**

The workspace picker is local and shared by the running app. It has no password accounts. The local glossary is small, and live MySQL and API behavior remain unverified.