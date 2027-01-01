"""Authentication, tokens, RBAC decorators, and password management (Stories 1-6)."""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable, Dict, Optional, Tuple

from flask import current_app, flash, g, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app import login_limiter
from app.auth import normalize_role
from app.controllers.base_controller import BaseController
from app.controllers.alert_controller import AlertService
from app.models.user_model import UserModel
from app.services.mailer import Mailer
from app.validation import password_error_message, password_failures, valid_email_address

logger = logging.getLogger(__name__)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def login_required(view_fn: Callable) -> Callable:
    """Require an active authenticated user in session."""

    @wraps(view_fn)
    def wrapped(*args, **kwargs):
        if not getattr(g, "current_user", None):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        return view_fn(*args, **kwargs)

    return wrapped


def role_required(*roles: str) -> Callable:
    """Enforce role-based access control (Story 5)."""
    allowed = {r for r in (normalize_role(role) for role in roles) if r is not None}

    def decorator(view_fn: Callable) -> Callable:
        @wraps(view_fn)
        def wrapped(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.full_path))
            if normalize_role(user.get("role")) not in allowed:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Forbidden: insufficient role permissions."}), 403
                return redirect(url_for("auth.forbidden_notice")), 403
            return view_fn(*args, **kwargs)

        return wrapped

    return decorator


class AuthController(BaseController):
    """Business logic for Stories 1-6."""

    def __init__(self, db) -> None:
        super().__init__(db)
        self.users = UserModel(db)

    @staticmethod
    def _send_email_or_log(to_email: str, subject: str, body: str) -> None:
        Mailer.send_or_log(current_app.config, to_email, subject, body)

    def register(
        self,
        name: str,
        email: str,
        password: str,
        role: str,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        clean_name = (name or "").strip()
        clean_email = (email or "").strip().lower()
        normalized = normalize_role(role)
        clean_role = normalized if normalized in {"seeker", "employer"} else ""

        if len(clean_name) < 2:
            return False, "Full name must be at least 2 characters.", None
        if not valid_email_address(clean_email):
            return False, "Please enter a valid email address.", None
        failures = password_failures(password or "", clean_email)
        if failures:
            return False, password_error_message(failures), None
        if not clean_role:
            return False, "Role must be either Job Seeker or Employer.", None
        if self.users.find_by_email(clean_email):
            return False, "An account with this email already exists.", None

        pw_hash = generate_password_hash(password)
        user_id = self.users.create_user(clean_name, clean_email, pw_hash, clean_role, verified=0)

        # Generate an administrator alert for the new registration.
        try:
            AlertService(self.db).user_registered(user_id, clean_name, clean_role)
        except Exception:
            logger.exception("Non-critical follow-up failed in register")

        raw_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=int(current_app.config.get("VERIFY_TOKEN_EXPIRY_HOURS", 24))
        )
        self.users.create_token(user_id, "verify", hash_token(raw_token), expires_at)

        verify_url = url_for("auth.verify_email", token=raw_token, _external=True)
        self._send_email_or_log(
            clean_email,
            "Verify your Jobmart Nepal account",
            f"Welcome to Jobmart Nepal!\nClick to verify your email (valid 24h): {verify_url}",
        )
        return True, "Account created! Please verify your email link to activate login.", {
            "user_id": user_id,
            "verify_token": raw_token,
            "verify_url": verify_url,
        }

    def resend_verification(self, email: str) -> Tuple[str, Optional[str]]:
        clean_email = (email or "").strip().lower()
        user = self.users.find_by_email(clean_email)
        # Same message for every email, so nobody can check who has an account
        msg = "If that account still needs verifying, a new link has been sent. Wait a minute before retrying."
        if (
            not user
            or not user.get("active")
            or user.get("verified")
            or self.users.has_recent_token(int(user["id"]), "verify")
        ):
            return msg, None

        raw_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=int(current_app.config.get("VERIFY_TOKEN_EXPIRY_HOURS", 24))
        )
        self.users.create_token(int(user["id"]), "verify", hash_token(raw_token), expires_at)
        verify_url = url_for("auth.verify_email", token=raw_token, _external=True)
        self._send_email_or_log(
            clean_email,
            "Verify your Jobmart Nepal account",
            f"Click to verify your email (valid 24h): {verify_url}",
        )
        return msg, verify_url

    def verify_email_token(self, raw_token: str) -> Tuple[bool, str]:
        if not raw_token:
            return False, "Verification token is missing."
        row = self.users.find_valid_token("verify", hash_token(raw_token.strip()))
        if not row:
            return False, "This verification link is invalid or has expired."
        self.users.verify_user(int(row["user_id"]))
        self.users.mark_token_used(int(row["id"]))
        return True, "Your email is verified! You can now log in."

    def login(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        clean_email = (email or "").strip().lower()
        limit_key = f"{clean_email}|{request.remote_addr}"
        if login_limiter.is_blocked(limit_key):
            return False, "Too many failed attempts. Please try again in 15 minutes.", None

        user = self.users.find_by_email(clean_email)
        # Uniform error message prevents account enumeration (Story 3)
        uniform_err = "Invalid email or password."

        if not user or not check_password_hash(user["password_hash"], password or ""):
            login_limiter.record_failure(limit_key)
            return False, uniform_err, None
        if not user.get("active"):
            return False, "This account is inactive.", None
        if not user.get("verified"):
            return False, "Please verify your email address before logging in.", None

        login_limiter.clear(limit_key)
        session.clear()
        session.permanent = True
        session["user_id"] = int(user["id"])
        session["role"] = user["role"]
        session["_csrf_token"] = secrets.token_urlsafe(32)
        try:
            self.db.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) "
                "VALUES (%s, %s, %s, %s)",
                (int(user["id"]), "user_login", str(user["id"]), "Successful login"),
            )
        except Exception:
            logger.exception("Could not record successful login for user %s", user["id"])
        return True, f"Welcome back, {user['name']}.", user

    def request_password_reset(self, email: str) -> Tuple[bool, str, Optional[str]]:
        clean_email = (email or "").strip().lower()
        user = self.users.find_by_email(clean_email)
        generic_msg = (
            "If an account exists for that email, a single-use password reset link has been sent."
        )
        if not user or not user.get("active"):
            return True, generic_msg, None

        raw_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=int(current_app.config.get("RESET_TOKEN_EXPIRY_MINUTES", 30))
        )
        self.users.create_token(int(user["id"]), "reset", hash_token(raw_token), expires_at)
        reset_url = url_for("auth.reset_password", token=raw_token, _external=True)
        self._send_email_or_log(
            clean_email,
            "Jobmart Nepal Password Reset",
            f"Use this single-use link within 30 minutes to reset your password:\n{reset_url}",
        )
        return True, generic_msg, raw_token

    def reset_password_with_token(self, raw_token: str, new_password: str) -> Tuple[bool, str]:
        row = self.users.find_valid_token("reset", hash_token((raw_token or "").strip()))
        if not row:
            return False, "Reset link is invalid or has expired."
        user = self.users.find_by_id(int(row["user_id"]))
        if not user:
            return False, "Reset link is invalid or has expired."
        failures = password_failures(new_password or "", user["email"])
        if failures:
            return False, password_error_message(failures)
        pw_hash = generate_password_hash(new_password)
        self.users.update_password(int(row["user_id"]), pw_hash)
        self.users.mark_token_used(int(row["id"]))
        return True, "Password updated successfully. Please log in."

    def change_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str,
    ) -> Tuple[bool, str]:
        user = self.users.find_by_id(user_id)
        if not user:
            return False, "Account not found."
        if not check_password_hash(user["password_hash"], old_password or ""):
            return False, "Current password is incorrect."
        failures = password_failures(new_password or "", user["email"])
        if failures:
            return False, password_error_message(failures)
        if old_password == new_password:
            return False, "New password must differ from current password."
        self.users.update_password(user_id, generate_password_hash(new_password))
        return True, "Your password has been updated."