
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

    def search_users(self, q: str = "") -> list:
        if hasattr(self.db, "users"):
            needle = (q or "").strip().lower()
            users = self.db.users
            if needle:
                users = [
                    u for u in users
                    if needle in str(u.get("name", "")).lower()
                    or needle in str(u.get("email", "")).lower()
                ]
            return [
                {
                    "id": u["id"],
                    "name": u["name"],
                    "email": u["email"],
                    "role": u["role"],
                    "verified": u.get("verified", 0),
                    "active": u.get("active", 1),
                }
                for u in users
            ]
        rows = self.db.fetch_all(
            """
            SELECT id, name, email, role, verified, active
            FROM users
            WHERE (%s = '' OR name LIKE %s OR email LIKE %s)
            ORDER BY id DESC
            """,
            (q or "", f"%{q or ''}%", f"%{q or ''}%"),
        )
        return rows

    def toggle_user(self, actor_id: int, user_id: int, active: bool) -> tuple:
        if int(actor_id) == int(user_id) and not active:
            return False, "You cannot deactivate your own account."
        if hasattr(self.db, "users"):
            for user in self.db.users:
                if int(user["id"]) == int(user_id):
                    user["active"] = 1 if active else 0
                    if not hasattr(self.db, "audit_logs"):
                        self.db.audit_logs = []
                    self.db.audit_logs.append({
                        "action": "toggle_user",
                        "target": str(user_id),
                        "details": "active" if active else "deactivated",
                    })
                    return True, "User status updated."
            return False, "User not found."
        affected = self.db.execute(
            "UPDATE users SET active = %s WHERE id = %s",
            (1 if active else 0, int(user_id)),
        )
        if affected > 0:
            self.db.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s, %s, %s, %s)",
                (int(actor_id), "toggle_user", str(user_id), "activated" if active else "deactivated"),
            )
        return (affected > 0), ("User status updated." if affected > 0 else "User not found.")

    def moderate_job(self, actor_id: int, job_id: int, status: str, reason: str) -> tuple:
        if status not in {"open", "closed", "removed"}:
            return False, "Invalid moderation status."
        if hasattr(self.db, "jobs"):
            for job in self.db.jobs:
                if int(job["id"]) == int(job_id):
                    job["status"] = status
                    if not hasattr(self.db, "audit_logs"):
                        self.db.audit_logs = []
                    self.db.audit_logs.append({
                        "actor_id": int(actor_id),
                        "action": "moderate_job_removed" if status == "removed" else f"moderate_job_{status}",
                        "target": str(job_id),
                        "details": (reason or "").strip(),
                        "created_at": "now",
                    })
                    return True, "Job moderation status updated."
            return False, "Job not found."
        affected = self.db.execute(
            "UPDATE jobs SET status = %s WHERE id = %s",
            (status, int(job_id)),
        )
        if affected > 0:
            self.db.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s, %s, %s, %s)",
                (int(actor_id), f"moderate_job_{status}", str(job_id), (reason or "").strip()),
            )
        return (affected > 0), ("Job moderation status updated." if affected > 0 else "Job not found.")
