import math
import re
import time
from datetime import date, datetime, timedelta

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from . import workspace
from .models import (
    Exam,
    Notification,
    Profile,
    ProgressRecord,
    Recommendation,
    Student,
    StudySession,
    Subject,
    Topic,
    db,
    now,
)
from .services.mail import make_otp, send_otp
from .services.analytics import dashboard_data, refresh_notifications
from .services.assistant import ai_available, answer
from .services.nlp import key_terms, related_topics
from .services.planning import generate, validate_slot
from .services.priority import rank_topics
from .services.workspaces import remove_workspace

pages = Blueprint("pages", __name__)

COLORS = [
    "#3568d4",  # blue
    "#168775",  # teal
    "#7857c7",  # purple
    "#6366f1",  # indigo
    "#a855f7",  # violet
    "#10b981",  # green
    "#f97316",  # orange
    "#ec4899",  # pink
    "#06b6d4",  # cyan
]

# ---------- small helpers ----------

def get(model, ident):
    item = db.session.get(model, ident)
    if item is None:
        abort(404)
    me = session.get("student_id")
    owner = None
    if model is Student:
        owner = item.id
    elif hasattr(item, "student_id"):
        owner = item.student_id
    elif hasattr(item, "subject"):
        owner = item.subject.student_id
    elif hasattr(item, "topic"):
        owner = item.topic.subject.student_id
    if owner is not None and owner != me:
        abort(404)
    return item

def number(value, low, high, label):
    try:
        result = int(value)
    except (ValueError, TypeError):
        raise ValueError("Enter a whole number for " + label + ".")

    if result < low or result > high:
        raise ValueError(
            label + " must be between " + str(low) + " and " + str(high) + "."
        )
    return result

def name_field(key, limit):
    value = request.form.get(key, "").strip()
    if not value or len(value) > limit:
        label = key.replace("_", " ").capitalize()
        raise ValueError(
            label + " is required (up to " + str(limit) + " characters)."
        )
    return value

def flash(message, tone):
    g.notice = (tone, message)

def back(endpoint, **kwargs):
    if hasattr(g, "notice"):
        session["notice"] = g.notice
    return redirect(url_for("pages." + endpoint, **kwargs))

def save_error(error):
    db.session.rollback()
    flash(str(error), "error")

# ---------- runs on every page ----------

@pages.app_context_processor
def shared():
    student = workspace.active_student()

    unread = 0
    if student:
        unread = Notification.query.filter_by(
            student_id=student.id,
            read_at=None,
        ).count()

    notice = getattr(g, "notice", None) or session.pop("notice", None)

    return {
        "student": student,
        "unread": unread,
        "today": date.today(),
        "colors": COLORS,
        "notice": notice,
    }

@pages.before_app_request
def open_local_workspace():
    # workspace pages must work even when nothing is selected
    allowed = (
        "static",
        "pages.login",
        "pages.register",
        "pages.verify_otp",
        "pages.resend_otp",
    )
    if request.endpoint in allowed:
        return None

    if workspace.active_student() is None:
        return redirect(url_for("pages.login"))


# ---------- auth: register with email OTP, login with ID + email ----------

_login_fails = {}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _start_otp(pending):
    otp = make_otp()
    pending["otp_hash"] = generate_password_hash(otp)
    pending["otp_expires"] = time.time() + 600
    pending["otp_tries"] = 0
    session["pending"] = pending
    try:
        send_otp(pending["email"], otp)
    except Exception:
        return False
    return True


@pages.before_app_request
def require_login():
    allowed = {"pages.login", "pages.register", "pages.verify_otp", "pages.resend_otp", "static"}
    if request.endpoint in allowed or request.endpoint is None:
        return None
    if not session.get("student_id"):
        flash("Please login first.", "error")
        return redirect(url_for("pages.login"))
    now = time.time()
    if now - session.get("last_active", now) > 900:
        session.clear()
        flash("Session expired. Please login again.", "error")
        return redirect(url_for("pages.login"))
    session["last_active"] = now
    return None

@pages.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")
    name = request.form.get("name", "").strip()
    login_id = request.form.get("login_id", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    error = None
    if not name or not login_id or not email or len(password) < 6:
        error = "Fill all fields. Password must be at least 6 characters."
    elif not EMAIL_RE.match(email):
        error = "Enter a valid email address."
    elif Student.query.filter_by(login_id=login_id).first():
        error = "That ID is already taken."
    elif Student.query.filter_by(email=email).first():
        error = "That email is already registered. Please log in."
    if error:
        return render_template("register.html", error=error,
                               name=name, login_id=login_id, email=email)
    pending = {"name": name, "login_id": login_id, "email": email,
               "password_hash": generate_password_hash(password)}
    if not _start_otp(pending):
        return render_template("register.html",
                               error="Could not send OTP email. Try again.",
                               name=name, login_id=login_id, email=email)
    return redirect(url_for("pages.verify_otp"))

@pages.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    pending = session.get("pending")
    if not pending:
        return redirect(url_for("pages.register"))
    if request.method == "GET":
        return render_template("verify_otp.html", email=pending["email"])
    otp = request.form.get("otp", "").strip()
    if time.time() > pending["otp_expires"]:
        return render_template("verify_otp.html", email=pending["email"],
                               error="OTP expired. Resend a new one.")
    if pending["otp_tries"] >= 5:
        session.pop("pending", None)
        return redirect(url_for("pages.register"))
    if not check_password_hash(pending["otp_hash"], otp):
        pending["otp_tries"] += 1
        session["pending"] = pending
        return render_template("verify_otp.html", email=pending["email"],
                               error="Wrong OTP. Try again.")
    student = Student(name=pending["name"], login_id=pending["login_id"],
                      email=pending["email"],
                      password_hash=pending["password_hash"],
                      profile=Profile())
    db.session.add(student)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return render_template("verify_otp.html", email=pending["email"],
                               error="ID or email already exists.")
    session.pop("pending", None)
    session["student_id"] = student.id
    flash("Account created. Welcome!", "success")
    return back("dashboard")

@pages.post("/resend-otp")
def resend_otp():
    pending = session.get("pending")
    if not pending:
        return redirect(url_for("pages.register"))
    _start_otp(pending)
    return redirect(url_for("pages.verify_otp"))

@pages.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    login_id = request.form.get("login_id", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    key = (request.remote_addr, login_id)
    fails = [t for t in _login_fails.get(key, []) if time.time() - t < 300]
    if len(fails) >= 5:
        return render_template("login.html", error="Too many attempts. Wait 5 minutes.", login_id=login_id, email=email)
    student = Student.query.filter_by(login_id=login_id, email=email).first()
    if (student is None or not student.password_hash
            or not check_password_hash(student.password_hash, password)):
        _login_fails[key] = fails + [time.time()]
        return render_template("login.html",
                               error="ID, email or password is wrong.",
                               login_id=login_id, email=email)
    _login_fails.pop(key, None)
    session.clear()
    session["student_id"] = student.id
    flash("Welcome back, " + student.name + "!", "success")
    return back("dashboard")

@pages.post("/logout")
def logout():
    session.pop("student_id", None)
    return redirect(url_for("pages.login"))

# ---------- workspaces ----------

@pages.route("/workspaces")
def workspaces():
    students = Student.query.filter_by(id=session.get("student_id")).all()

    rows = (
        db.session.query(Subject.student_id, db.func.count(Subject.id))
        .group_by(Subject.student_id)
        .all()
    )
    counts = dict(rows)

    return render_template(
        "workspaces.html",
        students=students,
        counts=counts,
    )

@pages.post("/workspaces/create")
def create_workspace():
    try:
        name = name_field("name", 100)
        student = Student(name=name, profile=Profile())
        db.session.add(student)
        db.session.commit()

        current_app.config["ACTIVE_STUDENT_ID"] = student.id
        flash("Local workspace created.", "success")
        return back("dashboard")
    except ValueError as error:
        save_error(error)
        return back("workspaces")

@pages.post("/workspaces/<int:ident>/open")
def select_workspace(ident):
    student = get(Student, ident)
    current_app.config["ACTIVE_STUDENT_ID"] = student.id
    flash("Local workspace opened.", "success")
    return back("dashboard")

@pages.route("/workspaces/<int:ident>/delete", methods=["GET", "POST"])
def delete_workspace(ident):
    student = get(Student, ident)

    if request.method == "GET":
        return render_template("delete_workspace.html", target=student)

    was_current = workspace.active_id() == student.id
    remove_workspace(student)

    if was_current:
        current_app.config["ACTIVE_STUDENT_ID"] = None

    flash("Workspace and its study records deleted.", "success")
    return back("workspaces")

@pages.post("/workspaces/close")
def close_workspace():
    current_app.config["ACTIVE_STUDENT_ID"] = None
    return back("workspaces")

# ---------- dashboard and subjects ----------

@pages.route("/")
def dashboard():
    refresh_notifications()
    data = dashboard_data()
    return render_template(
        "dashboard.html",
        section="overview",
        ranked=rank_topics()[:4],
        **data,
    )

@pages.route("/subjects")
def subjects():
    all_subjects = workspace.subjects().order_by(Subject.id).all()
    return render_template(
        "subjects.html",
        section="subjects",
        subjects=all_subjects,
    )

@pages.post("/subjects")
def add_subject():
    try:
        name = name_field("name", 100)
        color = request.form.get("color", COLORS[0])
        if color not in COLORS:
            raise ValueError("Choose a listed color.")

        subject = Subject(
            student_id=workspace.active_id(),
            name=name,
            color=color,
        )
        db.session.add(subject)
        db.session.commit()
        flash("Subject added.", "success")
    except IntegrityError:
        save_error(ValueError("A subject with this name already exists."))
    except ValueError as error:
        save_error(error)

    return back("subjects")

@pages.route("/subjects/<int:ident>")
def subject_detail(ident):
    return render_template(
        "subject.html",
        section="subjects",
        subject=get(Subject, ident),
    )

@pages.post("/subjects/<int:ident>/edit")
def edit_subject(ident):
    subject = get(Subject, ident)
    try:
        subject.name = name_field("name", 100)

        color = request.form.get("color")
        if color not in COLORS:
            raise ValueError("Choose a listed color.")
        subject.color = color

        db.session.commit()
        flash("Subject updated.", "success")
    except IntegrityError:
        save_error(ValueError("A subject with this name already exists."))
    except ValueError as error:
        save_error(error)

    return back("subject_detail", ident=ident)

@pages.post("/subjects/<int:ident>/delete")
def delete_subject(ident):
    subject = get(Subject, ident)

    for topic in subject.topics:
        StudySession.query.filter_by(topic_id=topic.id).delete()
        ProgressRecord.query.filter_by(topic_id=topic.id).delete()
        Recommendation.query.filter_by(topic_id=topic.id).delete()

    db.session.delete(subject)
    db.session.commit()
    flash("Subject and its study records removed.", "success")
    return back("subjects")

# ---------- topics and exams ----------

@pages.post("/subjects/<int:ident>/topics")
def add_topic(ident):
    subject = get(Subject, ident)
    try:
        topic = Topic(
            subject=subject,
            name=name_field("name", 120),
            difficulty=number(request.form.get("difficulty"), 1, 5, "Difficulty"),
            importance=number(request.form.get("importance"), 1, 5, "Importance"),
        )
        db.session.add(topic)
        db.session.commit()
        flash("Topic added.", "success")
    except ValueError as error:
        save_error(error)

    return back("subject_detail", ident=ident)

@pages.post("/topics/<int:ident>/edit")
def edit_topic(ident):
    topic = get(Topic, ident)
    subject_id = topic.subject_id

    try:
        topic.name = name_field("name", 120)
        topic.difficulty = number(
            request.form.get("difficulty"), 1, 5, "Difficulty"
        )
        topic.importance = number(
            request.form.get("importance"), 1, 5, "Importance"
        )
        topic.completed = request.form.get("completed") == "on"
        db.session.commit()
        flash("Topic updated.", "success")
    except ValueError as error:
        save_error(error)

    return back("subject_detail", ident=subject_id)

@pages.post("/topics/<int:ident>/progress")
def add_progress(ident):
    topic = get(Topic, ident)
    try:
        score = float(request.form.get("score", ""))
        if not math.isfinite(score) or score < 0 or score > 100:
            raise ValueError("Score must be between 0 and 100.")

        record = ProgressRecord(topic_id=ident, score=score)
        db.session.add(record)
        db.session.commit()
        flash("Practice score recorded.", "success")
    except ValueError as error:
        save_error(error)

    return back("subject_detail", ident=topic.subject_id)

@pages.post("/topics/<int:ident>/delete")
def delete_topic(ident):
    topic = get(Topic, ident)
    subject_id = topic.subject_id

    StudySession.query.filter_by(topic_id=ident).delete()
    ProgressRecord.query.filter_by(topic_id=ident).delete()
    Recommendation.query.filter_by(topic_id=ident).delete()

    db.session.delete(topic)
    db.session.commit()
    flash("Topic and its study records removed.", "success")
    return back("subject_detail", ident=subject_id)

@pages.post("/subjects/<int:ident>/exams")
def add_exam(ident):
    subject = get(Subject, ident)
    try:
        exam_date = date.fromisoformat(request.form.get("exam_date", ""))
        exam = Exam(
            subject=subject,
            label=name_field("label", 100),
            exam_date=exam_date,
        )
        db.session.add(exam)
        db.session.commit()
        flash("Exam added.", "success")
    except ValueError as error:
        if str(error).startswith("Label"):
            save_error(error)
        else:
            save_error(ValueError("Enter an exam name and a valid date."))

    return back("subject_detail", ident=ident)

@pages.post("/exams/<int:ident>/delete")
def delete_exam(ident):
    exam = get(Exam, ident)
    subject_id = exam.subject_id

    db.session.delete(exam)
    db.session.commit()
    flash("Exam removed.", "success")
    return back("subject_detail", ident=subject_id)

# ---------- planner ----------

@pages.route("/planner")
def planner():
    try:
        first = date.fromisoformat(request.args.get("week", ""))
    except ValueError:
        first = date.today()

    # always show the week starting on Monday
    first = first - timedelta(days=first.weekday())
    days = [first + timedelta(days=i) for i in range(7)]

    all_sessions = workspace.sessions().order_by(StudySession.starts_at).all()

    groups = []
    for day in days:
        day_sessions = []
        for session in all_sessions:
            if session.starts_at.date() == day:
                day_sessions.append(session)
        groups.append((day, day_sessions))

    return render_template(
        "planner.html",
        section="planner",
        groups=groups,
        first=first,
        previous=first - timedelta(days=7),
        following=first + timedelta(days=7),
        topics=workspace.topics().order_by(Topic.id).all(),
    )

@pages.post("/planner/generate")
def generate_plan():
    try:
        first = date.fromisoformat(request.form.get("first_day", ""))
        days = number(request.form.get("days"), 1, 14, "Days")

        if first < date.today():
            raise ValueError("Choose today or a future date.")

        count = generate(first, days)

        if count:
            flash("Created " + str(count) + " study sessions.", "success")
        else:
            flash("Created 0 study sessions.", "info")

        return back("planner", week=first.isoformat())
    except ValueError as error:
        save_error(error)
        return back("planner")

def session_values():
    topic_id = number(request.form.get("topic_id"), 1, 2147483647, "Topic")
    topic = get(Topic, topic_id)
    start = datetime.fromisoformat(request.form.get("starts_at", ""))
    minutes = number(request.form.get("minutes"), 25, 180, "Minutes")

    if start < datetime.now():
        raise ValueError("Choose a future start time.")

    return topic, start, minutes

def planner_week(start):
    day = start.date()
    monday = day - timedelta(days=day.weekday())
    return monday.isoformat()

@pages.post("/planner/sessions")
def add_session():
    try:
        topic, start, minutes = session_values()

        issue = validate_slot(start, minutes)
        if issue:
            raise ValueError(issue)

        session = StudySession(
            topic=topic,
            starts_at=start,
            minutes=minutes,
            notes="",
        )
        db.session.add(session)
        db.session.commit()
        flash("Session added.", "success")
        return back("planner", week=planner_week(start))
    except ValueError as error:
        save_error(error)

    return back("planner", week=request.form.get("week") or None)

@pages.post("/planner/sessions/<int:ident>/edit")
def edit_session(ident):
    session = get(StudySession, ident)
    try:
        if session.status != "planned":
            raise ValueError("Only planned sessions can be edited.")

        topic, start, minutes = session_values()

        issue = validate_slot(start, minutes, exclude=ident)
        if issue:
            raise ValueError(issue)

        session.topic = topic
        session.starts_at = start
        session.minutes = minutes
        db.session.commit()
        flash("Session updated.", "success")
        return back("planner", week=planner_week(start))
    except ValueError as error:
        save_error(error)

    return back("planner", week=request.form.get("week") or None)

@pages.post("/planner/sessions/<int:ident>/delete")
def delete_session(ident):
    session = get(StudySession, ident)
    week = planner_week(session.starts_at)

    if session.status != "planned":
        flash("Only planned sessions can be removed.", "error")
    else:
        db.session.delete(session)
        db.session.commit()
        flash("Session removed.", "success")

    return back("planner", week=week)

# ---------- study sessions ----------

@pages.route("/sessions")
def sessions():
    items = (
        workspace.sessions()
        .order_by(StudySession.starts_at.desc())
        .all()
    )
    return render_template(
        "sessions.html",
        section="sessions",
        sessions=items,
    )

@pages.post("/sessions/<int:ident>/start")
def start_session(ident):
    session = get(StudySession, ident)

    active = workspace.sessions().filter(
        StudySession.status == "active"
    ).first()

    if session.status != "planned" or active:
        flash("Finish the active session before starting another.", "error")
    else:
        session.status = "active"
        session.started_at = now()
        db.session.commit()
        flash("Study session started.", "success")

    return back("sessions")

@pages.post("/sessions/<int:ident>/complete")
def complete_session(ident):
    session = get(StudySession, ident)
    try:
        if session.status != "active":
            raise ValueError("Start the session before completing it.")

        minutes = number(
            request.form.get("actual_minutes"), 1, 1440, "Actual minutes"
        )
        notes = request.form.get("notes", "").strip()
        if len(notes) > 3000:
            raise ValueError("Notes must be 3,000 characters or fewer.")

        session.actual_minutes = minutes
        session.notes = notes
        session.status = "completed"
        db.session.commit()
        flash("Session completed and recorded.", "success")
    except ValueError as error:
        save_error(error)

    return back("sessions")

# ---------- analytics and assistant ----------

@pages.route("/analytics")
def analytics():
    return render_template(
        "analytics.html",
        section="analytics",
        **dashboard_data(),
    )

@pages.route("/assistant")
def assistant():
    return render_template(
        "assistant.html",
        section="assistant",
        topics=workspace.topics().order_by(Topic.name).all(),
        ai_available=ai_available(),
    )

@pages.post("/assistant/ask")
def ask():
    mode = request.form.get("mode", "explain")
    text = request.form.get("text", "").strip()

    if mode not in ("explain", "summarize", "quiz"):
        return jsonify(
            error="Enter up to 6,000 characters and choose a study tool."
        ), 400
    if not text or len(text) > 6000:
        return jsonify(
            error="Enter up to 6,000 characters and choose a study tool."
        ), 400

    topic_id = request.form.get("topic_id", "")
    topic = None
    if topic_id.isdigit():
        topic = db.session.get(Topic, int(topic_id))

    context = ""
    if topic:
        context = topic.subject.name + " · " + topic.name

    use_ai = request.form.get("use_ai") == "on" and ai_available()
    result, source = answer(mode, text, context, use_ai=use_ai)

    terms = []
    suggestions = []
    try:
        candidates = []
        all_topics = workspace.topics().order_by(Topic.name).all()
        for item in all_topics:
            if topic and item.id == topic.id:
                continue
            label = item.subject.name + " · " + item.name
            candidates.append({"id": item.id, "label": label})

        terms = key_terms(text)
        suggestions = related_topics(text, candidates)
    except Exception:
        current_app.logger.warning(
            "Study assistant suggestions could not be generated.",
            exc_info=True,
        )

    return jsonify(
        answer=result,
        source=source,
        key_terms=terms,
        related_topics=suggestions,
        ai_fallback=use_ai and source != "OpenAI",
    )

# ---------- profile, notifications, priorities ----------

@pages.route("/profile", methods=["GET", "POST"])
def profile():
    student = workspace.active_student()
    student_profile = student.profile

    if request.method == "POST":
        try:
            name = name_field("name", 100)
            daily = number(
                request.form.get("daily_minutes"), 25, 720, "Weekday minutes"
            )
            weekend = number(
                request.form.get("weekend_minutes"), 25, 720, "Weekend minutes"
            )
            start = request.form.get("start_time", "")
            datetime.strptime(start, "%H:%M")  # just to check the format

            student.name = name
            student_profile.daily_minutes = daily
            student_profile.weekend_minutes = weekend
            student_profile.start_time = start
            db.session.commit()
            flash("Profile saved.", "success")
            return back("profile")
        except ValueError as error:
            save_error(error)

    return render_template(
        "profile.html",
        section="profile",
        profile=student_profile,
    )

@pages.route("/notifications")
def notifications():
    refresh_notifications()

    items = (
        Notification.query
        .filter_by(student_id=workspace.active_id())
        .order_by(Notification.created_at.desc())
        .all()
    )
    return render_template(
        "notifications.html",
        section="notifications",
        items=items,
    )

@pages.post("/notifications/read")
def read_notifications():
    items = Notification.query.filter_by(
        student_id=workspace.active_id(),
        read_at=None,
    ).all()

    for item in items:
        item.read_at = now()

    db.session.commit()
    flash("Notifications marked as read.", "success")
    return back("notifications")

@pages.route("/priorities")
def priorities():
    return render_template(
        "priorities.html",
        section="priorities",
        ranked=rank_topics(),
    )