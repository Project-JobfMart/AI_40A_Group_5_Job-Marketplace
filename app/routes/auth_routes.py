"""
AuthRoutes - bundles authentication, recovery, landing page, and dashboard routes.
"""
from flask import Blueprint

from app.auth import login_required
from app.controllers.auth_controller import AuthController


class AuthRoutes:
    def __init__(self):
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()

    def register(self):
        # Public routes
        self.bp.route("/")(self.controller.home)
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
