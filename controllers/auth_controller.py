"""
=============================================================
OOP Concept: INHERITANCE & POLYMORPHISM (Auth Controller)
=============================================================
- AuthController INHERITS from BaseController.
- Handles: registration (#1), email verification (#2), login (#3),
  reset password (#4), logout, dashboard, change password (#6).
- The controller USES the models - this is Composition.
=============================================================
"""
import re

from flask import render_template, redirect, url_for, session, flash, request

from app.controllers.base_controller import BaseController
from app.mailer import Mailer
from app.models.candidate_profile import CandidateProfile
from app.models.candidate_skill import CandidateSkill
from app.models.company_profile import CompanyProfile
from app.models.job import Job
from app.models.user import User

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthController(BaseController):
    """
    Inherits from BaseController:
      - get_form_data()
      - is_logged_in()
      - get_current_user_id()
      - flash_and_redirect()
    """

    def __init__(self):
        """Create the model objects (Composition: this class HAS these objects)."""
        self.user_model = User()
        self.profile_model = CandidateProfile()
        self.skill_model = CandidateSkill()
        self.company_model = CompanyProfile()
        self.job_model = Job()

    # ── Home: Redirect to login ─────────────────────────────

    def home(self):
        return redirect(url_for("auth.login"))

    # ── Register (User Story #1) ────────────────────────────

    def register(self):
        if self.is_logged_in():
            return redirect(url_for("auth.dashboard"))

        if request.method == "POST":
            name, email, role = self.get_form_data("name", "email", "role")
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")

            # Validation
            if not name or not email or not password or not confirm:
                flash("All fields are required.", "danger")
                return render_template("register.html")

            if len(name) > 100:
                flash("Name must be under 100 characters.", "danger")
                return render_template("register.html")

            if len(email) > 150 or not EMAIL_PATTERN.match(email):
                flash("Please enter a valid email address.", "danger")
                return render_template("register.html")

            if role not in ("candidate", "employer"):
                flash("Please choose Job Seeker or Employer.", "danger")
                return render_template("register.html")

            if len(password) < 6 or len(password) > 128:
                flash("Password must be 6 to 128 characters.", "danger")
                return render_template("register.html")

            if password != confirm:
                flash("Passwords do not match.", "danger")
                return render_template("register.html")

            # Create a new User object and check email
            new_user = User(name=name, email=email, password=password, role=role)

            if new_user.email_exists():
                flash("Email already exists.", "danger")
                return redirect(url_for("auth.register"))

            new_user.save()
            self._send_verification(new_user.name, new_user.email, new_user.verify_token)

            return self.flash_and_redirect(
                "Registration successful! Check your email and click the link to verify "
                "your account, then login.", "success", "auth.login"
            )

        return render_template("register.html")

    # ── Email verification (User Story #2) ──────────────────

    def _send_verification(self, name, email, token):
        link = self.build_link("auth.verify_email", token=token)
        Mailer.send(
            email, "Verify your JobMart email",
            f"Hi {name},\n\nPlease verify your email by opening this link:\n{link}\n",
        )

    def verify_email(self, token):
        if self.user_model.verify_email(token):
            return self.flash_and_redirect(
                "Email verified! You can login now.", "success", "auth.login"
            )
        return self.flash_and_redirect(
            "This verification link is invalid or already used.", "danger",
            "auth.resend_verification",
        )

    def resend_verification(self):
        if request.method == "POST":
            (email,) = self.get_form_data("email")
            token = self.user_model.new_verify_token(email) if email else None
            if token:
                self._send_verification("there", email, token)
            # Same message either way, so nobody can test which emails exist
            return self.flash_and_redirect(
                "If that account needs verification, a new link has been sent.",
                "info", "auth.login",
            )
        return render_template("resend_verification.html")

    # ── Login (User Story #3) ───────────────────────────────

    def login(self):
        if self.is_logged_in():
            return redirect(url_for("auth.dashboard"))

        if request.method == "POST":
            (email,) = self.get_form_data("email")
            password = request.form.get("password", "")  # don't strip passwords

            if not email or not password:
                flash("Email and password are required.", "danger")
                return render_template("login.html")

            # Use the User model to find the user
            user_data = self.user_model.find_by("email", email.lower())

            if user_data:
                user = User.from_db(user_data)
                if user.check_password(password):
                    if not user.email_verified:
                        flash("Please verify your email first.", "warning")
                        return render_template("login.html", show_resend=True)

                    session.clear()
                    session["user_id"] = user_data["id"]
                    session["user_name"] = user_data["name"]
                    session["role"] = user_data["role"]
                    return self.flash_and_redirect(
                        "Login successful!", "success", "auth.dashboard"
                    )

            flash("Invalid email or password.", "danger")

        return render_template("login.html")

    # ── Logout ──────────────────────────────────────────────

    def logout(self):
        session.clear()
        return self.flash_and_redirect("Logged out successfully.", "success", "auth.login")

    # ── Dashboard (what you see depends on your role) ───────

    def dashboard(self):
        user_id = self.get_current_user_id()
        role = self.get_current_role()
        info = {}

        if role == "admin":
            info["total_users"] = self.user_model.count_all()
        elif role == "employer":
            info["has_company"] = self.company_model.find_by_user(user_id) is not None
            info["open_jobs"] = self.job_model.count_for_employer(user_id, "open")
            info["closed_jobs"] = self.job_model.count_for_employer(user_id, "closed")
        else:
            info["has_profile"] = self.profile_model.find_by_user(user_id) is not None
            info["skill_count"] = self.skill_model.count_for_user(user_id)

        return render_template("dashboard.html", info=info)

    # ── Reset password (User Story #4) ──────────────────────

    def forgot_password(self):
        if request.method == "POST":
            (email,) = self.get_form_data("email")
            token = self.user_model.new_reset_token(email) if email else None
            if token:
                link = self.build_link("auth.reset_password", token=token)
                Mailer.send(
                    email, "Reset your JobMart password",
                    f"Open this link to choose a new password (valid for 1 hour):\n{link}\n\n"
                    "If you did not ask for this, ignore this email.",
                )
            # Same message either way, so nobody can test which emails exist
            return self.flash_and_redirect(
                "If that email is registered, a reset link has been sent.", "info", "auth.login"
            )
        return render_template("forgot_password.html")

    def reset_password(self, token):
        user_row = self.user_model.find_by_reset_token(token)
        if not user_row:
            return self.flash_and_redirect(
                "This reset link is invalid or has expired.", "danger", "auth.forgot_password"
            )

        if request.method == "POST":
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")

            if len(password) < 6 or len(password) > 128:
                flash("Password must be 6 to 128 characters.", "danger")
                return render_template("reset_password.html", token=token)

            if password != confirm:
                flash("Passwords do not match.", "danger")
                return render_template("reset_password.html", token=token)

            self.user_model.update_password(user_row["id"], password)
            return self.flash_and_redirect(
                "Password reset! Please login with your new password.", "success", "auth.login"
            )

        return render_template("reset_password.html", token=token)

    # ── Change password (User Story #6) ─────────────────────

    def change_password(self):
        user_id = self.get_current_user_id()

        if request.method == "POST":
            current = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm = request.form.get("confirm_password", "")

            if not current or not new_password or not confirm:
                flash("All fields are required.", "danger")
                return render_template("change_password.html")

            user_data = self.user_model.find_by_id(user_id)
            if not user_data:
                session.clear()
                return redirect(url_for("auth.login"))

            if not User.from_db(user_data).check_password(current):
                flash("Current password is incorrect.", "danger")
                return render_template("change_password.html")

            if len(new_password) < 6 or len(new_password) > 128:
                flash("New password must be 6 to 128 characters.", "danger")
                return render_template("change_password.html")

            if new_password == current:
                flash("New password must be different from the current one.", "danger")
                return render_template("change_password.html")

            if new_password != confirm:
                flash("New passwords do not match.", "danger")
                return render_template("change_password.html")

            self.user_model.update_password(user_id, new_password)
            return self.flash_and_redirect(
                "Password changed successfully!", "success", "auth.dashboard"
            )

        return render_template("change_password.html")
