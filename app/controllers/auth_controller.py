import sqlite3

from flask import flash, redirect, render_template, request, session, url_for
from pymysql.err import IntegrityError

from app.auth import normalize_role
from app.controllers.base_controller import BaseController
from app.models.user import User
from app.validation import (
    clean_form,
    password_error_message,
    password_failures,
    valid_email_address,
    validate_password_change,
    validate_registration,
)
from app.controllers.auth import verification_controller

FIELDS = ("role", "name", "company_name", "email", "password", "confirm_password", "accepted_terms")


class AuthController(BaseController):
    def home(self):
        return redirect(url_for("auth.login"))

    def login(self):
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        selected_role = request.form.get("role", "")
        error = None
        status = 200

        if request.method == "POST":
            role = normalize_role(selected_role)
            if not email or not password or not selected_role:
                error = "Email, password and account type are required."
                status = 400
            elif role is None:
                error = "Choose a valid account type."
                status = 400
            else:
                user = User.find_by_email(email)
                if (
                    not user
                    or not User.check_password(user, password)
                    or normalize_role(user.get("role")) != role
                ):
                    error = "Invalid email, password, or account type."
                    status = 401
                elif not user["is_verified"]:
                    error = "Verify your email address before logging in."
                    status = 403
                else:
                    session.clear()
                    session["user_id"] = user["id"]
                    session["role"] = role
                    session.permanent = request.form.get("remember") == "on"
                    return redirect(url_for("dashboard.root"))

        return render_template(
            "auth/login.html",
            error=error,
            email=email,
            selected_role=selected_role,
        ), status

    def register(self):
        if request.method == "POST":
            data = clean_form(dict(zip(FIELDS, self.get_form_data(*FIELDS))))
            errors = validate_registration(data)
            status = 422

            if not errors and User.email_exists(data["email"]):
                errors["email"] = "An account with this email already exists."
                status = 409

            if not errors:
                try:
                    User.create(
                        name=data["name"],
                        email=data["email"],
                        password=data["password"],
                        role=data["role"],
                        company_name=data["company_name"] if data["role"] == "employer" else None,
                    )
                except (IntegrityError, sqlite3.IntegrityError):  # concurrent duplicate registration
                    errors["email"] = "An account with this email already exists."
                    status = 409
                else:
                    session.clear()
                    session["verify_email"] = data["email"]
                    flash(
                        "Account created. Check your email for a verification code.",
                        "success",
                    )
                    delivery_error = verification_controller.start_verification(
                        data["email"]
                    )
                    if delivery_error:
                        flash(delivery_error, "warning")
                    return redirect(url_for("verification.page"))

            # Re-show the form with errors. Passwords are never sent back to the browser.
            form = {k: data[k] for k in ("role", "name", "company_name", "email")}
            form["accepted_terms"] = data["accepted_terms"]
            return render_template("register.html", errors=errors, form=form), status

        return render_template("register.html", errors={}, form={"role": "candidate"})

    def change_password(self):
        user = User.find_by_id(session["user_id"])
        if user is None:  # the account no longer exists: end this session
            session.pop("user_id", None)
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))

        if request.method == "POST":
            current, new, confirm = self.get_form_data("current_password", "new_password", "confirm_new_password")
            errors = validate_password_change(current, new, confirm, user["email"])
            if not errors and not User.check_password(user, current):
                errors["current_password"] = "Your current password is incorrect."
            if not errors:
                User.update_password(user["id"], new)  # always the logged-in user, never an id from the form
                flash("Your password has been changed.", "success")
                return redirect(url_for("auth.change_password"))
            return render_template("change_password.html", errors=errors, email=user["email"]), 422

        return render_template("change_password.html", errors={}, email=user["email"])

    def reset_password(self):
        email = request.form.get("email", "").strip().lower()
        errors = {}
        status = 200

        if request.method == "POST":
            action = request.form.get("action")
            if action == "send_code":
                if not valid_email_address(email):
                    errors["email"] = "Enter a valid email address."
                    status = 422
                else:
                    verification_controller.start_password_reset(email)
                    flash(
                        "If a verified account exists for this address, a reset code was sent.",
                        "info",
                    )
                    return render_template(
                        "auth/reset_password.html", email=email, errors={}
                    )
            elif action == "reset":
                code = request.form.get("code", "").strip()
                new_password = request.form.get("new_password", "")
                confirm_password = request.form.get("confirm_password", "")
                if not valid_email_address(email):
                    errors["email"] = "Enter a valid email address."
                failed = password_failures(new_password, email)
                if failed:
                    errors["new_password"] = password_error_message(failed)
                if confirm_password != new_password:
                    errors["confirm_password"] = "Passwords don't match."

                if not errors:
                    user, code_error = verification_controller.consume_password_reset(
                        email, code
                    )
                    if code_error:
                        errors["code"] = code_error
                        status = 422
                    else:
                        User.update_password(user["user_id"], new_password)
                        session.clear()
                        flash("Your password has been reset. You can now log in.", "success")
                        return redirect(url_for("auth.login"))
            else:
                errors["action"] = "Choose whether to request a code or reset your password."
                status = 400

        return (
            render_template("auth/reset_password.html", email=email, errors=errors),
            status,
        )
