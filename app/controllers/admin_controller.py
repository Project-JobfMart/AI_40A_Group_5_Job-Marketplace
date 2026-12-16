"""Administrator user management and job moderation controller (Stories 29, 30)."""

from typing import Tuple

from app.models.admin_model import AdminModel
from app.models.user_model import UserModel


class AdminController:
    """Handles admin user toggles, job moderation, and audit logging."""

    def __init__(self, db) -> None:
        self.db = db
        self.admin = AdminModel(db)
        self.users = UserModel(db)

    def toggle_user_active(
        self,
        actor_id: int,
        target_user_id: int,
        active: bool,
    ) -> Tuple[bool, str]:
        if int(actor_id) == int(target_user_id) and not active:
            return False, "You cannot deactivate your own administrator account."
        target = self.users.find_by_id(target_user_id)
        if not target:
            return False, "User not found."
        self.admin.set_user_active(target_user_id, active)
        action = "activate_user" if active else "deactivate_user"
        self.admin.log_action(actor_id, action, f"user:{target_user_id}", target["email"])
        state_word = "activated" if active else "deactivated"
        return True, f"User {target['email']} {state_word}."

    def moderate_job(
        self,
        actor_id: int,
        job_id: int,
        new_status: str,
        reason: str = "",
    ) -> Tuple[bool, str]:
        if new_status not in {"open", "closed", "removed"}:
            return False, "Invalid moderation status."
        affected = self.admin.moderate_job_status(job_id, new_status)
        if not affected:
            return False, "Job posting not found."
        self.admin.log_action(
            actor_id,
            f"moderate_job_{new_status}",
            f"job:{job_id}",
            reason.strip()[:200],
        )
        return True, f"Job #{job_id} set to '{new_status}' and logged."
