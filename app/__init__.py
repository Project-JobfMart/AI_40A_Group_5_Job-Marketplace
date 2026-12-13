"""
Application Factory - creates and configures the Flask app (MVC + OOP Blueprints).
"""
import hmac
import os

from flask import Flask, abort, render_template, request, session
import pymysql

import config
from app.database import Database


def create_app(init_db=True):
    """Application Factory - creates and configures the Flask app."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
        static_url_path="/static",
    )
    app.secret_key = config.SECRET_KEY
    app.config.setdefault("UPLOAD_FOLDER", os.path.join(app.instance_path, "cvs"))
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    app.config["DATABASE_READY"] = False
    if init_db:
        with app.app_context():
            try:
                Database.create_tables()
            except pymysql.MySQLError as error:
                app.logger.warning(
                    "MySQL initialization failed. Check MYSQL_HOST, MYSQL_USER, "
                    "MYSQL_PASSWORD, and MYSQL_DATABASE: %s",
                    error,
                )
            else:
                app.config["DATABASE_READY"] = True

    @app.before_request
    def csrf_protect():
        if "csrf_token" not in session:
            session["csrf_token"] = os.urandom(16).hex()

        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf_token", "")
            if not token or not expected or not hmac.compare_digest(token, expected):
                abort(403)

    @app.context_processor
    def inject_template_globals():
        token = session.get("csrf_token", "")
        return {"csrf_token": token, "csrf": token}

    from app.routes.auth_routes import AuthRoutes
    from app.routes.candidate_routes import CandidateRoutes
    from app.routes.company_routes import CompanyRoutes
    from app.controllers.cv_controller import CVController
    from app.controllers.search_controller import SearchController
    from app.models.cv_model import CVModel
    from app.models.search_model import SearchModel
    from app.routes.cv_routes import CVRoutes
    from app.routes.job_routes import JobRoutes
    from app.routes.search_routes import SearchRoutes

    for routes in (AuthRoutes(), CandidateRoutes(), CompanyRoutes(), JobRoutes()):
        app.register_blueprint(routes.register())

    cv_controller = CVController(
        CVModel(Database.connect), app.config["UPLOAD_FOLDER"]
    )
    search_controller = SearchController(SearchModel(Database.connect))
    app.register_blueprint(CVRoutes(cv_controller).blueprint)
    app.register_blueprint(
        SearchRoutes(search_controller).blueprint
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

    @app.errorhandler(pymysql.MySQLError)
    def database_error(error):
        app.logger.error("MySQL request failed: %s", error)
        return render_template("errors/503.html"), 503

    return app
