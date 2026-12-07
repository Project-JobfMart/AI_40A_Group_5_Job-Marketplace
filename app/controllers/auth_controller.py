import sqlite3

from flask import flash, redirect, render_template, request, session, url_for
from pymysql.err import IntegrityError

from app.controllers.base_controller import BaseController
from app.models.user import User
from app.validation import clean_form, validate_password_change, validate_registration

FIELDS = ("role", "name", "company_name", "email", "password", "confirm_password", "accepted_terms")


class AuthController(BaseController):
    def home(self):
        return redirect(url_for("auth.login"))

    def login(self):
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = User.find_by_email(email)
            if user is None or not User.check_password(user, password):
                flash("Invalid email or password.", "error")
                return render_template("auth/login.html", form={"email": email}), 422

            session["user_id"] = user["id"]
            session["role"] = user["role"]
            flash("You are now logged in.", "success")
            return redirect(url_for("auth.change_password"))

        return render_template("auth/login.html")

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
