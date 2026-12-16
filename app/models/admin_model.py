"""Admin user management, job moderation, and audit logging model (Stories 29, 30)."""

from typing import Any, Dict, List, Optional

from app.database import Database
from app.models.base_model import BaseModel


class AdminModel(BaseModel):
    """Handles administrator queries, moderation actions, and audit logs."""

    table_name = "audit_logs"

    def __init__(self, db: Database) -> None:
        super().__init__(db)

    def search_users(
        self,
        q: str = "",
        role: str = "",
        active_filter: str = "",
    ) -> List[Dict[str, Any]]:
        clauses = ["1 = 1"]
        params: List[Any] = []
        if q and q.strip():
            like = f"%{q.strip()}%"
            clauses.append("(name LIKE %s OR email LIKE %s)")
            params.extend([like, like])
        if role in {"seeker", "employer", "admin"}:
            clauses.append("role = %s")
            params.append(role)
        if active_filter in {"0", "1"}:
            clauses.append("active = %s")
            params.append(int(active_filter))

        where_sql = " AND ".join(clauses)
        return self.db.fetch_all(
            f"""
            SELECT id, name, email, role, verified, active, created_at
            FROM users
            WHERE {where_sql}
            ORDER BY created_at DESC, id DESC
            """,
            tuple(params),
        )

    def set_user_active(self, user_id: int, active: bool) -> int:
        return self.db.execute(
            "UPDATE users SET active = %s WHERE id = %s",
            (1 if active else 0, int(user_id)),
        )

    def list_jobs_for_moderation(self, q: str = "", status: str = "") -> List[Dict[str, Any]]:
        clauses = ["1 = 1"]
        params: List[Any] = []
        if q and q.strip():
            like = f"%{q.strip()}%"
            clauses.append("(j.title LIKE %s OR c.name LIKE %s)")
            params.extend([like, like])
        if status in {"open", "closed", "removed"}:
            clauses.append("j.status = %s")
            params.append(status)

        where_sql = " AND ".join(clauses)
        return self.db.fetch_all(
            f"""
            SELECT j.id, j.title, j.location, j.type, j.status, j.created_at,
                   c.name AS company_name, u.email AS owner_email
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            JOIN users u ON u.id = c.owner_id
            WHERE {where_sql}
            ORDER BY j.created_at DESC, j.id DESC
            """,
            tuple(params),
        )

    def moderate_job_status(self, job_id: int, status: str) -> int:
        if status not in {"open", "closed", "removed"}:
            return 0
        return self.db.execute(
            "UPDATE jobs SET status = %s WHERE id = %s",
            (status, int(job_id)),
        )

    def log_action(
        self,
        actor_id: Optional[int],
        action: str,
        target: str,
        details: str = "",
    ) -> int:
        return self.db.execute(
            "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s, %s, %s, %s)",
            (int(actor_id) if actor_id else None, action[:80], target[:160], details[:255]),
        )

    def list_audit_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT al.*, u.name AS actor_name, u.email AS actor_email
            FROM audit_logs al
            LEFT JOIN users u ON u.id = al.actor_id
            ORDER BY al.created_at DESC, al.id DESC
            LIMIT %s
            """,
            (int(limit),),
        )

    def get_platform_stats(self) -> Dict[str, int]:
        row = self.db.fetch_one(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS users_count,
                (SELECT COUNT(*) FROM jobs WHERE status = 'open') AS open_jobs_count,
                (SELECT COUNT(*) FROM applications) AS applications_count,
                (SELECT COUNT(*) FROM evaluation_pairs) AS eval_pairs_count,
                (SELECT COUNT(*) FROM taxonomy_relations) AS taxonomy_count
            """
        )
        return {k: int(v or 0) for k, v in (row or {}).items()}
