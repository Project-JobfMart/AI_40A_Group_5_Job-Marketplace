from typing import Any, Dict, List, Optional

from app.database import Database


class LogsModel:

    def __init__(self, db: Database):
        self.db = db

    def add_log(
        self,
        actor: Dict,
        action: str,
        target_type: str,
        target_id: Optional[int],
        details: str = ""
    ) -> int:

        return self.db.execute(
            """
            INSERT INTO audit_logs
                (actor_id, actor_email, action,
                 target_type, target_id, details)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                actor.get("id"),
                actor.get("email", ""),
                action,
                target_type,
                target_id,
                (details or "")[:500]
            )
        )

    def list_logs(self, limit: int = 100) -> List[Dict[str, Any]]:

        return self.db.fetch_all(
            """
            SELECT id, actor_id, actor_email,
                   action, target_type, target_id,
                   details, created_at
            FROM audit_logs
            ORDER BY created_at DESC, id DESC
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
    