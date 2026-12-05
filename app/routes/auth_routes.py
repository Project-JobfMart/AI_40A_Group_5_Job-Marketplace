
from flask import Blueprint, render_template, request, redirect, url_for, session
from app.controllers.auth_controllers import AuthController

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        result, status = AuthController.login(request.form)

        if status != 200:
            return render_template(
                "auth/login.html",
                error=result["error"]
            ), status

        session["user_id"] = result["user_id"]
        session["role"] = result["role"]

        return redirect(url_for("home"))

    return render_template("auth/login.html")
