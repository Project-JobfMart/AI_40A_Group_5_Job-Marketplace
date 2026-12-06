
from flask import Blueprint, render_template

from app.auth import login_required
from app.controllers.auth_controller import AuthController

auth_bp = Blueprint("auth", __name__)
controller = AuthController()


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    return controller.login()


@auth_bp.route("/register")
def register():
    return render_template("auth/register.html")


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    return controller.change_password()
