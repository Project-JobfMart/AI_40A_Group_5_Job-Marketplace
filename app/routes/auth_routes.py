"""
AuthRoutes - bundles authentication, recovery, landing page, and dashboard routes.
"""
from flask import Blueprint
from flask import Blueprint, render_template

from app.auth import login_required
from app.controllers.auth_controller import AuthController


class AuthRoutes:
    def __init__(self):
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()

    def register(self):
        # Public routes
        self.bp.route("/")(self.controller.home)
        # Candidate CV storage and demo keyword-search pages run in the browser.
        self.bp.add_url_rule(
            "/find-jobs", endpoint="find_jobs",
            view_func=login_required(lambda: render_template("auth/find-jobs.html")),
        )
        self.bp.add_url_rule(
            "/cv", endpoint="cv_preview",
            view_func=login_required(lambda: render_template("cv-preview.html")),
        )
        self.bp.add_url_rule(
            "/cv/upload", endpoint="cv_upload",
            view_func=login_required(lambda: render_template("upload-cv.html")),
        )
        self.bp.route("/login", methods=["GET", "POST"])(self.controller.login)
        self.bp.route("/register", methods=["GET", "POST"])(self.controller.register)
        self.bp.route("/logout")(self.controller.logout)
        self.bp.route("/verify-email/<token>")(self.controller.verify_email)
        self.bp.route("/resend-verification", methods=["GET", "POST"])(self.controller.resend_verification)
        self.bp.route("/forgot-password", methods=["GET", "POST"])(self.controller.forgot_password)
        self.bp.route("/reset-password/<token>", methods=["GET", "POST"])(self.controller.reset_password)

        # Protected routes
        self.bp.route("/change-password", methods=["GET", "POST"])(login_required(self.controller.change_password))
        self.bp.route("/dashboard")(login_required(self.controller.dashboard))
        return self.bp
