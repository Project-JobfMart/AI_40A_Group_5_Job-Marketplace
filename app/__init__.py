import hmac
import os

from flask import Flask, abort, render_template, request, session

import config
from app.database import Database


def create_app():
    # STEP 1: Create the Flask application
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # STEP 2: Initialize database tables
    with app.app_context():
        Database.create_tables()

    # STEP 3: Set up CSRF protection
    @app.before_request
    def csrf_protect():
        if "csrf_token" not in session:
            session["csrf_token"] = os.urandom(16).hex()
        if request.method == "POST":
            token = request.form.get("csrf_token", "")
            # compare_digest = constant-time comparison (bytes avoids errors on odd characters)
            if not token or not hmac.compare_digest(token.encode(), session["csrf_token"].encode()):
                abort(403)

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": session.get("csrf_token", "")}

    # STEP 4: Register route blueprints
    from app.routes.auth_routes import AuthRoutes

    auth_routes = AuthRoutes()
    app.register_blueprint(auth_routes.register())

    # STEP 5: Register error handlers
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
