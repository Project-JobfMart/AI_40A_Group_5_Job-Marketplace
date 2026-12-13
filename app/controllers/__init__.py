from app.controllers.auth_controller import AuthController
from app.controllers.base_controller import BaseController
from app.controllers.candidate_controller import CandidateController
from app.controllers.company_controller import CompanyController
from app.controllers.job_controller import JobController


__all__ = [
    "AuthController",
    "BaseController",
    "CandidateController",
    "CompanyController",
    "JobController",
]
import os
from flask import Flask, redirect, session
from models.py import db, Job


def create_app(config=None):
    app = Flask(__name__, static_folder="../static", static_url_path="")
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI="sqlite:///jobmart.db",
        UPLOAD_FOLDER=os.path.join(app.instance_path, "cvs"),
        MAX_CONTENT_LENGTH=6 * 1024 * 1024,
        SESSION_COOKIE_SAMESITE="Lax",
        DEMO=False,
    )
    app.config.update(config or {})
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)

    from .cv import bp as cv_bp
    from .jobs import bp as jobs_bp
    app.register_blueprint(cv_bp)
    app.register_blueprint(jobs_bp)

    @app.get("/")
    def home():
        return redirect("/find-jobs.html")

    if app.config["DEMO"]:  # stand-in login; use your own in production
        @app.get("/demo-login/<role>")
        def demo_login(role):
            employer = role == "employer"
            session.update(user_id=2 if employer else 1, role="employer" if employer else "seeker")
            return redirect("/application-details.html?id=1" if employer else "/find-jobs.html")

    with app.app_context():
        db.create_all()
    return app


def seed():
    if Job.query.first():
        return
    rows = [
        ("Python Flask Backend Developer", "Leapfrog Technology", "Kathmandu", "Python,Flask,PostgreSQL,REST APIs,Docker", "Build backend services.", 2, "2–4 Years", "NPR 90,000 – 1,30,000 / mo", 92),
        ("Software Engineer — Python & AI Matching", "Fusemachines Nepal", "Lalitpur", "Python,NLP,scikit-learn,SQL", "Improve AI job matching.", 1, "1–3 Years", "NPR 75,000 – 1,10,000 / mo", 88),
        ("Full-Stack Web Developer (Flask / React)", "CloudFactory", "Kathmandu", "Flask,JavaScript,React,Tailwind CSS", "Develop web features.", 2, "2+ Years", "NPR 85,000 – 1,20,000 / mo", 81),
    ]
    keys = "title company city skills description min_exp exp pay match".split()
    db.session.add_all(Job(employer_id=2, **dict(zip(keys, r))) for r in rows)
    db.session.commit()
