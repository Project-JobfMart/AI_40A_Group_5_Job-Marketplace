from typing import Any, Dict, List, Optional

from app.database import Database


class LogsModel:

    def __init__(self, db: Database):
        self.db = db

    def list_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT l.id, l.actor_id, u.email AS actor_email, l.action,
                   l.target, l.details, l.created_at
            FROM audit_logs l
            LEFT JOIN users u ON u.id = l.actor_id
            ORDER BY l.created_at DESC, l.id DESC
            LIMIT %s
            """,
            (int(limit),)
        )

    def count_logs(self) -> int:

        row = self.db.fetch_one(
            "SELECT COUNT(*) AS total FROM audit_logs",
            ()
        )

        return int(row["total"]) if row else 0
    