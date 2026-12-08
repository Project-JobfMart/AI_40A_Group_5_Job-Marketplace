"""
Base Controller - parent class for all controllers (Inheritance & Encapsulation).
"""
from flask import flash, redirect, request, session, url_for


class BaseController:
    """Shared helper methods inherited by all feature controllers."""

    def get_form_data(self, *fields):
        """Read and strip multiple form inputs in a single call."""
        return tuple(request.form.get(field, "").strip() for field in fields)

    def is_logged_in(self):
        return "user_id" in session

    def get_current_user_id(self):
        return session.get("user_id")

    def get_current_role(self):
        return session.get("role")

    def flash_and_redirect(self, message, category, endpoint, **values):
        flash(message, category)
        return redirect(url_for(endpoint, **values))
