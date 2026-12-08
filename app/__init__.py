
import hmac
import os
import sys

from flask import Flask, abort, render_template, request, session
import pymysql

from app.auth import current_role, get_role_menu
import config
from app.database import Database


def create_app():
    app = Flask(__name__)

    app.secret_key = config.SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    @app.context_processor
    def role_context():
        role = current_role()
        return {
            "current_role": role,
            "role_menu": get_role_menu(role),
        }

    # Initialize database without preventing the web server from starting.
    app.config["DATABASE_READY"] = False
    with app.app_context():
        try:
            Database.create_tables()
            app.config["DATABASE_READY"] = True
        except pymysql.MySQLError as exc:
            print(
                "WARNING: MySQL is unavailable. Set MYSQL_HOST, MYSQL_USER, "
                "MYSQL_PASSWORD, and MYSQL_DATABASE. "
                f"Database error: {exc}",
                file=sys.stderr,
            )

    # CSRF protection
    @app.before_request
    def csrf_protect():
        if "csrf_token" not in session:
            session["csrf_token"] = os.urandom(16).hex()

        if request.method == "POST":
            if request.endpoint and request.endpoint.startswith("verification."):
                return
            token = request.form.get("csrf_token", "")

            if not token or not hmac.compare_digest(
                token.encode(), session["csrf_token"].encode()
            ):
                abort(403)

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": session.get("csrf_token", "")}

    # Register routes using existing blueprints
    from app.routes import register_routes
    register_routes(app)

    # Error handlers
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
