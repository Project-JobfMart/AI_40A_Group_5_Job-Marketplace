"""
OOP Concept: ENCAPSULATION (Route Registration)
AuthRoutes bundles the blueprint and its controller; register() wires URLs to controller methods.
"""
from flask import Blueprint

from app.auth import login_required
from app.controllers.auth_controller import AuthController


class AuthRoutes:
    def __init__(self):
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()

    def register(self):
        # PUBLIC routes (no login needed)
        self.bp.route("/")(self.controller.home)
        self.bp.route("/login", methods=["GET", "POST"])(self.controller.login)
        self.bp.route("/register", methods=["GET", "POST"])(self.controller.register)
        self.bp.route("/reset-password", methods=["GET", "POST"])(self.controller.reset_password)
        # PROTECTED routes (login required)
        self.bp.route("/change-password", methods=["GET", "POST"])(login_required(self.controller.change_password))
        return self.bp
