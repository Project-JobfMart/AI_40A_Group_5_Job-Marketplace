"""Base OOP Controller class preserved from GitHub repository architecture."""

from typing import Any, Tuple

from flask import flash, g, jsonify, redirect, request, session, url_for


class BaseController:
    """Shared helper methods inherited by all OOP feature controllers."""

    def __init__(self, db: Any) -> None:
        self.db = db

    def get_form_data(self, *fields: str) -> Tuple[str, ...]:
        """Read and strip multiple form inputs in a single call."""
        return tuple((request.form.get(field) or "").strip() for field in fields)

    def is_logged_in(self) -> bool:
        return bool(getattr(g, "current_user", None) or "user_id" in session)

    def get_current_user_id(self) -> Any:
        user = getattr(g, "current_user", None)
        return user.get("id") if user else session.get("user_id")

    def get_current_role(self) -> Any:
        user = getattr(g, "current_user", None)
        return user.get("role") if user else session.get("role")

    def flash_and_redirect(self, message: str, category: str, endpoint: str, **values: Any):
        flash(message, category)
        return redirect(url_for(endpoint, **values))

    def json_error(self, message: str, status: int = 400):
        return jsonify({"error": message}), status
