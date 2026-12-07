import sqlite3

from flask import flash, redirect, render_template, request, session, url_for
from pymysql.err import IntegrityError

from app.auth import normalize_role
from app.controllers.base_controller import BaseController
from app.models.user import User
from app.validation import clean_form, validate_password_change, validate_registration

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
                    flash(f"Account created for {data['email']}. You can now log in.", "success")
                    return redirect(url_for("auth.login"))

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
