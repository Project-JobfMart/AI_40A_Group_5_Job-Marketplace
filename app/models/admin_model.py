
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
