"""
=============================================================
OOP Concept: Bringing it all together (App Factory)
=============================================================
- This file creates the Flask application.
- It uses our OOP classes: Database, AuthRoutes, CandidateRoutes,
  CompanyRoutes, JobRoutes.
- The create_app() function is called a "Factory" pattern
  - it creates and configures an object (the Flask app).
=============================================================
"""
import hmac
import os

from flask import Flask, abort, render_template, request, session

import config
from app.database import Database


def create_app():
    """Application Factory - creates and configures the Flask app."""
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # Initialize database tables using our Database class
    with app.app_context():
        Database.create_tables()  # Static method - called on the class

    # CSRF protection
    @app.before_request
    def csrf_protect():
        if "csrf_token" not in session:
            session["csrf_token"] = os.urandom(16).hex()

        if request.method == "POST":
            token = request.form.get("csrf_token", "")
            if not token or not hmac.compare_digest(token, session.get("csrf_token", "")):
                abort(403)

    # Register route blueprints using OOP route classes
    # (imported inside the function to avoid a circular import)
    from app.routes.auth_routes import AuthRoutes
    from app.routes.candidate_routes import CandidateRoutes
    from app.routes.company_routes import CompanyRoutes
    from app.routes.job_routes import JobRoutes

    for routes in (AuthRoutes(), CandidateRoutes(), CompanyRoutes(), JobRoutes()):
        app.register_blueprint(routes.register())

    # Error pages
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
