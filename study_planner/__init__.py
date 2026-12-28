from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import inspect

from .config import settings
from .models import Profile, Student, db

def create_app(config=None):
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    # make sure the instance folder exists, the database lives there
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    app.config.from_mapping(settings(app.instance_path))
    if config:
        app.config.update(config)

    db.init_app(app)
    CSRFProtect(app)

    @app.after_request
    def security_headers(response):
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        return response

    from .routes import pages
    app.register_blueprint(pages)

    from .seed import register_commands
    register_commands(app)

    if app.config["AUTO_INIT"]:
        with app.app_context():
            # check before create_all, otherwise we can't tell if it's new
            is_new_database = not inspect(db.engine).has_table("students")

            db.create_all()

            if is_new_database:
                student = Student(name="Student", profile=Profile())
                db.session.add(student)
                db.session.commit()

            first_student = Student.query.order_by(Student.id).first()
            if first_student:
                app.config["ACTIVE_STUDENT_ID"] = first_student.id
            else:
                app.config["ACTIVE_STUDENT_ID"] = None

    return app
