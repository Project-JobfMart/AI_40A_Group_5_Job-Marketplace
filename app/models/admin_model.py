
"""Admin queries: dashboard and password data."""

from typing import Dict, Optional

from app.database import Database
from app.models.base_model import BaseModel


class AdminModel(BaseModel):
    table_name = "users"

    def __init__(self, db: Database) -> None:
        super().__init__(db)

    # ---------- Dashboard graph data ----------

    def graph_user_roles(self):
        return self.db.fetch_all(
            """
            SELECT role AS label, COUNT(*) AS total
            FROM users
            GROUP BY role
            ORDER BY total DESC
            """,
            (),
        )

    def graph_job_statuses(self):
        return self.db.fetch_all(
            """
            SELECT status AS label, COUNT(*) AS total
            FROM jobs
            GROUP BY status
            ORDER BY total DESC
            """,
            (),
        )

    def graph_application_statuses(self):
        return self.db.fetch_all(
            """
            SELECT status AS label, COUNT(*) AS total
            FROM applications
            GROUP BY status
            ORDER BY total DESC
            """,
            (),
        )

    def graph_application_trends(self):
        return self.db.fetch_all(
            """
            SELECT DATE_FORMAT(created_at, '%%Y-%%m') AS month,
                   COUNT(*) AS total
            FROM applications
            GROUP BY DATE_FORMAT(created_at, '%%Y-%%m')
            ORDER BY month ASC
            LIMIT 12
            """,
            (),
        )

    # ---------- Dashboard statistics ----------

    def _count(self, sql: str) -> int:
        row = self.db.fetch_one(sql, ())
        return int(row["n"]) if row else 0

    def dashboard_stats(self) -> Dict[str, int]:
        return {
            "registered_users": self._count(
                "SELECT COUNT(*) AS n FROM users"
            ),
            "open_jobs": self._count(
                "SELECT COUNT(*) AS n FROM jobs WHERE status = 'open'"
            ),
            "applications": self._count(
                "SELECT COUNT(*) AS n FROM applications"
            ),
        }

    # ---------- Password management ----------

    def get_password_hash(self, user_id: int) -> Optional[str]:
        row = self.db.fetch_one(
            """
            SELECT password_hash
            FROM users
            WHERE id = %s
            """,
            (int(user_id),),
        )

        return row["password_hash"] if row else None

    def set_password_hash(self, user_id: int, password_hash: str) -> int:
        return self.db.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE id = %s
            """,
            (password_hash, int(user_id)),
        )

    # ---------- Users and moderation ----------

    def list_users(self, q: str = "", role: str = "", active: str = ""):
        like = f"%{q}%"
        return self.db.fetch_all(
            """
            SELECT id, name, email, role, verified, active FROM users
            WHERE (%s = '' OR name LIKE %s OR email LIKE %s)
              AND (%s = '' OR role = %s) AND (%s = '' OR active = %s)
            ORDER BY id DESC
            """,
            (q, like, like, role, role, active, active),
        )

    def list_jobs_for_moderation(self, q: str = "", status: str = ""):
        like = f"%{q}%"
        return self.db.fetch_all(
            """
            SELECT j.id, j.title, j.status, c.name AS company_name, u.email AS owner_email
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            JOIN users u ON u.id = c.owner_id
            WHERE (%s = '' OR j.title LIKE %s OR c.name LIKE %s)
              AND (%s = '' OR j.status = %s)
            ORDER BY j.id DESC
            """,
            (q, like, like, status, status),
        )

    def list_audit_logs(self, limit: int = 100):
        return self.db.fetch_all(
            """
            SELECT l.created_at, u.email AS actor_email, l.action, l.target, l.details
            FROM audit_logs l LEFT JOIN users u ON u.id = l.actor_id
            ORDER BY l.id DESC LIMIT %s
            """,
            (int(limit),),
        )

    def eval_pair_count(self) -> int:
        return self._count("SELECT COUNT(*) AS n FROM evaluation_pairs")

    def list_companies(self):
        return self.db.fetch_all(
            """
            SELECT c.id, c.name, c.website, c.verified, u.email AS owner_email
            FROM companies c
            JOIN users u ON u.id = c.owner_id
            ORDER BY c.verified ASC, c.id DESC
            """
        )

    def set_company_verified(self, company_id: int, verified: bool) -> int:
        return self.db.execute(
            "UPDATE companies SET verified = %s WHERE id = %s",
            (1 if verified else 0, int(company_id)),
        )