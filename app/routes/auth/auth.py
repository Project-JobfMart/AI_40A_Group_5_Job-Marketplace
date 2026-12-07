
from flask import Blueprint, render_template

from app.controllers.auth_controller import AuthController

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    return AuthController().login()


@auth_bp.route("/register")
def register():
    return render_template("auth/register.html")
