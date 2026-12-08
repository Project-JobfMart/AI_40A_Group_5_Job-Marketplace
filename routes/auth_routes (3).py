"""
=============================================================
OOP Concept: ENCAPSULATION (Route Registration)
=============================================================
- AuthRoutes is a class that bundles all auth-related
  routes together - this is Encapsulation.
- The controller object is stored inside the class.
- The register() method wires URLs to controller methods.
=============================================================
"""
from flask import Blueprint

from app.auth import login_required
from app.controllers.auth_controller import AuthController


class AuthRoutes:
    """Registers all authentication-related URL routes."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()

    def register(self):
        """Connect URLs to controller methods. Returns the blueprint."""
        c = self.controller

        # Public routes (no login needed)
        self.bp.route("/")(c.home)
        self.bp.route("/register", methods=["GET", "POST"])(c.register)                       # #1
        self.bp.route("/verify/<token>")(c.verify_email)                                      # #2
        self.bp.route("/resend-verification", methods=["GET", "POST"])(c.resend_verification) # #2
        self.bp.route("/login", methods=["GET", "POST"])(c.login)                             # #3
        self.bp.route("/logout")(c.logout)
        self.bp.route("/forgot-password", methods=["GET", "POST"])(c.forgot_password)         # #4
        self.bp.route("/reset-password/<token>", methods=["GET", "POST"])(c.reset_password)   # #4

        # Protected routes (login required)
        self.bp.route("/dashboard")(login_required(c.dashboard))
        self.bp.route("/change-password", methods=["GET", "POST"])(
            login_required(c.change_password))                                                # #6

        return self.bp
