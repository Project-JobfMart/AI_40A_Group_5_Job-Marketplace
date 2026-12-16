"""
Authentication Controller - Stories #1-#6 + Landing Page + Dashboard.
"""
from datetime import datetime, timedelta, timezone
import secrets

from flask import flash, redirect, render_template, request, session, url_for

import config
from app.auth import normalize_role
from app.controllers.base_controller import BaseController
from app.mailer import Mailer
from app.models.candidate_profile import CandidateProfile
from app.models.candidate_skill import CandidateSkill
from app.models.company_profile import CompanyProfile
from app.models.job import Job
from app.models.user import User
from app.validation import (
    clean_form,
    password_failures,
    password_error_message,
    validate_password_change,
    validate_registration,
)


class AuthController(BaseController):
    """Handles landing page, authentication, password recovery, and dashboard."""

    def __init__(self):
        self.user_model = User()
        self.job_model = Job()
        self.company_model = CompanyProfile()
        self.skill_model = CandidateSkill()

    def _public_base_url(self):
        if config.BASE_URL:
            return config.BASE_URL.rstrip("/")
        return request.url_root.rstrip("/")

    # ── Landing Page ────────────────────────────────────────

    def home(self):
        featured_jobs = []
        stats = {"open_jobs": 0, "companies": 0, "candidates": 0}
        try:
            featured_jobs, total_open = self.job_model.search_open(page=1, per_page=6)
            stats["open_jobs"] = total_open
            stats["companies"] = self.company_model.count_all()
            stats["candidates"] = self.user_model.count_all()
        except Exception:
            pass
        return render_template("landing.html", featured_jobs=featured_jobs, stats=stats)

    # ── Registration (#1) & Verification (#2) ───────────────

    def register(self):
        if self.is_logged_in():
            return redirect(url_for("auth.dashboard"))

        if request.method == "POST":
            form = clean_form(request.form)
            errors = validate_registration(form)
            if not errors and User.email_exists(form["email"]):
                errors["email"] = "An account with this email already exists."

            if errors:
                return render_template("auth/register.html", form=form, errors=errors)

            user_id = User.create(
                name=form["name"],
                email=form["email"],
                password=form["password"],
                role=form["role"],
                company_name=form["company_name"] if form["role"] == "employer" else None,
            )
            token = secrets.token_urlsafe(32)
            User.set_verify_token(user_id, token)
            verify_url = f"{self._public_base_url()}{url_for('auth.verify_email', token=token)}"
            Mailer.send(
                form["email"],
                "Verify your JobMart email",
                f"Hello {form['name']},\n\nConfirm your email address by visiting:\n{verify_url}\n",
            )
            return render_template(
                "auth/verification_pending.html",
                email=form["email"],
                smtp_configured=bool(config.SMTP_HOST),
            )

        return render_template("auth/register.html", form={"role": "candidate"}, errors={})


    def verify_email_token(self, raw_token: str) -> Tuple[bool, str]:
        if not raw_token:
            return False, "Verification token is missing."
        row = self.users.find_valid_token("verify", hash_token(raw_token.strip()))
        if not row:
            return False, "This verification link is invalid or has expired."
        self.users.verify_user(int(row["user_id"]))
        self.users.mark_token_used(int(row["id"]))
        self.admin.log_action(int(row["user_id"]), "email_verified", f"user:{row['user_id']}", "")
        return True, "Your email is verified! You can now log in."
        
    def resend_verification(self):
        if request.method == "POST":
            (email,) = self.get_form_data("email")
            email = email.lower()
            user = User.find_by_email(email) if email else None
            if user and not user.get("email_verified"):
                token = secrets.token_urlsafe(32)
                User.set_verify_token(user["id"], token)
                verify_url = f"{self._public_base_url()}{url_for('auth.verify_email', token=token)}"
                Mailer.send(
                    user["email"],
                    "Verify your JobMart email",
                    f"Hello {user['name']},\n\nVerify your account at:\n{verify_url}\n",
                )
            flash(
                "If your account needs verification, a new link has been sent (check the server terminal).",
                "success",
            )
            return redirect(url_for("auth.resend_verification"))
        return render_template("auth/resend_verify.html")

    # ── Login (#3) & Logout ─────────────────────────────────

    def login(self):
        if self.is_logged_in():
            return redirect(url_for("auth.dashboard"))

        if request.method == "POST":
            (email, selected_role) = self.get_form_data("email", "role")
            password = request.form.get("password", "")
            email = email.lower()

            if not email or not password:
                return render_template(
                    "auth/login.html",
                    email=email,
                    selected_role=selected_role,
                    error="Email and password are required.",
                )

            user_data = User.find_by_email(email)
            if not user_data or not User.check_password(user_data, password):
                return render_template(
                    "auth/login.html",
                    email=email,
                    selected_role=selected_role,
                    error="Invalid email or password.",
                )

            if selected_role and normalize_role(selected_role) != normalize_role(user_data["role"]):
                return render_template(
                    "auth/login.html",
                    email=email,
                    selected_role=selected_role,
                    error="Selected account type does not match this email.",
                )

            if not user_data.get("email_verified"):
                return render_template(
                    "auth/login.html",
                    email=email,
                    selected_role=selected_role,
                    error="Please verify your email before signing in.",
                    verification_required=True,
                )

            session["user_id"] = user_data["id"]
            session["user_name"] = user_data["name"]
            session["user_email"] = user_data["email"]
            session["role"] = user_data["role"]
            return self.flash_and_redirect(
                f"Welcome back, {user_data['name']}!",
                "success",
                "auth.dashboard",
            )

        return render_template("auth/login.html", email="", selected_role="", error="")

    def logout(self):
        session.clear()
        return self.flash_and_redirect("Logged out successfully.", "success", "auth.home")

    # ── Password Reset (#4) & Change Password (#6) ──────────

    def forgot_password(self):
        if request.method == "POST":
            (email,) = self.get_form_data("email")
            email = email.lower()
            user = User.find_by_email(email) if email else None
            if user:
                token = secrets.token_urlsafe(32)
                expires = (
                    datetime.now(timezone.utc).replace(tzinfo=None)
                    + timedelta(hours=config.RESET_TOKEN_HOURS)
                )
                User.set_reset_token(user["id"], token, expires)
                reset_url = f"{self._public_base_url()}{url_for('auth.reset_password', token=token)}"
                Mailer.send(
                    user["email"],
                    "Reset your JobMart password",
                    f"Hello {user['name']},\n\nReset your password within {config.RESET_TOKEN_HOURS} hour(s):\n{reset_url}\n",
                )
            return self.flash_and_redirect(
                "If that email is registered, a password reset link has been sent (check the server terminal).",
                "success",
                "auth.login",
            )
        return render_template("auth/forgot_password.html", email="")

    def reset_password(self, token):
        user = User.find_by_reset_token(token)
        if not user:
            return self.flash_and_redirect(
                "This password reset link is invalid or has expired.",
                "danger",
                "auth.forgot_password",
            )

        if request.method == "POST":
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            failed = password_failures(password, user["email"])
            if failed:
                flash(password_error_message(failed), "danger")
                return render_template("auth/reset_password.html", token=token)
            if password != confirm:
                flash("Passwords don't match.", "danger")
                return render_template("auth/reset_password.html", token=token)

            User.update_password(user["id"], password)
            User.clear_reset_token(user["id"])
            return self.flash_and_redirect(
                "Your password has been reset. Please sign in.",
                "success",
                "auth.login",
            )

        return render_template("auth/reset_password.html", token=token)

    def change_password(self):
        if request.method == "POST":
            current = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm = request.form.get("confirm_password", "")
            user = User.find_by_id(self.get_current_user_id())
            if not user:
                session.clear()
                return redirect(url_for("auth.login"))

            errors = validate_password_change(current, new_password, confirm, user["email"])
            if not errors and not User.check_password(user, current):
                errors["current_password"] = "Current password is incorrect."

            if errors:
                for message in errors.values():
                    flash(message, "danger")
                return render_template("auth/change_password.html")

            User.update_password(user["id"], new_password)
            return self.flash_and_redirect(
                "Password updated successfully.",
                "success",
                "auth.dashboard",
            )

        return render_template("auth/change_password.html")

    # ── Dashboard ───────────────────────────────────────────

    def dashboard(self):
        user_id = self.get_current_user_id()
        role = self.get_current_role()
        info = {}

        if role == "admin":
            info["total_users"] = self.user_model.count_all()
            info["total_jobs"] = self.job_model.count_all()
        elif role == "employer":
            info["open_jobs"] = self.job_model.count_for_employer(user_id, "open")
            info["closed_jobs"] = self.job_model.count_for_employer(user_id, "closed")
            info["has_company"] = CompanyProfile.find_by_user(user_id) is not None
        else:
            info["skill_count"] = self.skill_model.count_by_user(user_id)
            info["has_profile"] = CandidateProfile.get_by_user(user_id) is not None

        return render_template("dashboard.html", info=info)
