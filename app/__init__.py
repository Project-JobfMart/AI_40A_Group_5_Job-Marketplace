import os
from flask import Flask, abort, redirect, render_template, session, url_for

from app.authz import (
    current_role,
    get_role_menu,
    login_required,
    role_required,
)

def create_app():

    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY",
        "development-only-change-this-secret-key",
    )

    @app.context_processor
    def role_context():
        role = current_role()
        return {
            "current_role": role,
            "role_menu": get_role_menu(role),
        }

    @app.route('/login')
    def login():
        return render_template('auth/login.html')

    @app.route('/')
    @login_required
    def root():
        role = current_role()
        dashboards = {
            "job_seeker": "job_seeker_dashboard",
            "employer": "employer_dashboard",
            "administrator": "administrator_dashboard",
        }
        if role not in dashboards:
            abort(403)
        return redirect(url_for(dashboards[role]))

    @app.route('/job-seeker/dashboard')
    @role_required("job_seeker")
    def job_seeker_dashboard():
        return render_template(
            'role_dashboard.html',
            dashboard_title='Job Seeker Dashboard',
            role='Job Seeker',
        )

    @app.route('/employer/dashboard')
    @role_required("employer")
    def employer_dashboard():
        return render_template(
            'role_dashboard.html',
            dashboard_title='Employer Dashboard',
            role='Employer',
        )

    @app.route('/administrator/dashboard')
    @role_required("administrator")
    def administrator_dashboard():
        return render_template(
            'role_dashboard.html',
            dashboard_title='Administrator Dashboard',
            role='Administrator',
        )

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        return render_template("errors/500.html"), 500

    return app