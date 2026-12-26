-- Generated from study_planner/models.py. Select an empty MySQL 8 database first.

CREATE TABLE students (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id)
);

CREATE TABLE profiles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	daily_minutes INTEGER NOT NULL, 
	weekend_minutes INTEGER NOT NULL, 
	start_time VARCHAR(5) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CHECK (daily_minutes BETWEEN 25 AND 720), 
	CHECK (weekend_minutes BETWEEN 25 AND 720), 
	UNIQUE (student_id), 
	FOREIGN KEY(student_id) REFERENCES students (id)
);

CREATE TABLE subjects (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	color VARCHAR(7) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	UNIQUE (student_id, name), 
	FOREIGN KEY(student_id) REFERENCES students (id)
);

CREATE INDEX ix_subjects_student_id ON subjects (student_id);

CREATE TABLE study_plans (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	first_day DATE NOT NULL, 
	days INTEGER NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CHECK (days BETWEEN 1 AND 14), 
	FOREIGN KEY(student_id) REFERENCES students (id)
);

CREATE INDEX ix_study_plans_student_id ON study_plans (student_id);

CREATE TABLE notifications (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	event_key VARCHAR(150) NOT NULL, 
	message VARCHAR(250) NOT NULL, 
	read_at DATETIME, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	UNIQUE (student_id, event_key), 
	FOREIGN KEY(student_id) REFERENCES students (id)
);

CREATE INDEX ix_notifications_student_id ON notifications (student_id);

CREATE TABLE topics (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	subject_id INTEGER NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	difficulty INTEGER NOT NULL, 
	importance INTEGER NOT NULL, 
	completed BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CHECK (difficulty BETWEEN 1 AND 5), 
	CHECK (importance BETWEEN 1 AND 5), 
	FOREIGN KEY(subject_id) REFERENCES subjects (id)
);

CREATE INDEX ix_topics_subject_id ON topics (subject_id);

CREATE TABLE exams (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	subject_id INTEGER NOT NULL, 
	exam_date DATE NOT NULL, 
	label VARCHAR(100) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(subject_id) REFERENCES subjects (id)
);

CREATE INDEX ix_exams_subject_id ON exams (subject_id);

CREATE INDEX ix_exams_exam_date ON exams (exam_date);

CREATE TABLE study_sessions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	plan_id INTEGER, 
	topic_id INTEGER NOT NULL, 
	starts_at DATETIME NOT NULL, 
	minutes INTEGER NOT NULL, 
	actual_minutes INTEGER, 
	status VARCHAR(16) NOT NULL, 
	started_at DATETIME, 
	notes TEXT NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CHECK (minutes BETWEEN 25 AND 180), 
	CHECK (status IN ('planned', 'active', 'completed')), 
	FOREIGN KEY(plan_id) REFERENCES study_plans (id), 
	FOREIGN KEY(topic_id) REFERENCES topics (id)
);

CREATE INDEX ix_study_sessions_plan_id ON study_sessions (plan_id);

CREATE INDEX ix_study_sessions_topic_id ON study_sessions (topic_id);

CREATE INDEX ix_study_sessions_starts_at ON study_sessions (starts_at);

CREATE TABLE progress_records (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	topic_id INTEGER NOT NULL, 
	score FLOAT NOT NULL, 
	recorded_at DATETIME NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CHECK (score BETWEEN 0 AND 100), 
	FOREIGN KEY(topic_id) REFERENCES topics (id)
);

CREATE INDEX ix_progress_records_topic_id ON progress_records (topic_id);

CREATE INDEX ix_progress_records_recorded_at ON progress_records (recorded_at);

CREATE TABLE recommendations (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	topic_id INTEGER NOT NULL, 
	priority FLOAT NOT NULL, 
	method VARCHAR(30) NOT NULL, 
	explanation VARCHAR(300) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(topic_id) REFERENCES topics (id)
);

CREATE INDEX ix_recommendations_topic_id ON recommendations (topic_id);
