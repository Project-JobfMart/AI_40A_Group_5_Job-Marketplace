
"""Admin business rules: dashboard and password."""

import re
from typing import Any, Dict, Tuple

from werkzeug.security import check_password_hash, generate_password_hash

from app.models.admin_model import AdminModel


class PasswordService:
    """Handles password verification, hashing and validation."""

    MIN_LENGTH = 8

    def verify(self, stored_hash: str, password: str) -> bool:
        return bool(stored_hash) and check_password_hash(stored_hash, password)

    def hash(self, password: str) -> str:
        return generate_password_hash(password)

    def validate_new(self, current: str, new: str, confirm: str) -> str:
        if new != confirm:
            return "New password and confirmation do not match."

        if (
            len(new) < self.MIN_LENGTH
            or not re.search(r"[A-Za-z]", new)
            or not re.search(r"\d", new)
        ):
            return (
                f"New password must be at least {self.MIN_LENGTH} "
                "characters with a letter and a number."
            )

        if new == current:
            return "New password must be different from the current one."

        return ""


class AdminController:

    def __init__(self, db, admin=None) -> None:
        self.db = db
        self.admin = admin or AdminModel(db)
        self.passwords = PasswordService()

    # ---------- Admin Dashboard ----------

    def dashboard_data(self) -> Dict[str, Any]:
        return {
            "stats": self.admin.dashboard_stats(),
            "user_roles": self.admin.graph_user_roles(),
            "job_statuses": self.admin.graph_job_statuses(),
            "application_statuses": self.admin.graph_application_statuses(),
            "application_trends": self.admin.graph_application_trends(),
        }

    # ---------- Change Password ----------

    def change_password(
        self,
        actor: Dict[str, Any],
        current: str,
        new: str,
        confirm: str,
    ) -> Tuple[bool, str]:

        stored = self.admin.get_password_hash(actor["id"]) or ""

        if not self.passwords.verify(stored, current or ""):
            return False, "Current password is incorrect."

        error = self.passwords.validate_new(current, new, confirm)

        if error:
            return False, error

        self.admin.set_password_hash(
            actor["id"],
            self.passwords.hash(new),
        )

        return True, "Password updated."
