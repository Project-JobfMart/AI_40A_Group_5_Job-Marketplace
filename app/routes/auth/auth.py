
from flask import Blueprint, render_template, session

from app.auth import current_role, login_required
from app.controllers.auth_controller import AuthController

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def home():
    return AuthController().home()


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    return AuthController().login()


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    return AuthController().register()


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    return AuthController().change_password()


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    return AuthController().reset_password()


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template(
        "account_dashboard.html",
        role=current_role(),
        user_name=session.get("user_name", "there"),
    )
