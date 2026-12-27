from typing import Any, Dict, List, Optional

from app.database import Database


class LogsModel:

    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _where(user: str = "", date: str = ""):
        clauses = []
        params = []
        if user:
            clauses.append("u.email LIKE %s")
            params.append(f"%{user}%")
        if date:
            clauses.append("DATE(l.created_at) = %s")
            params.append(date)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        return where, tuple(params)

    def list_logs(self, limit: int = 100, user: str = "", date: str = "") -> List[Dict[str, Any]]:
        where, params = self._where(user, date)
        return self.db.fetch_all(
            """
            SELECT l.id, l.actor_id, u.email AS actor_email, l.action,
                   l.target, l.details, l.created_at
            FROM audit_logs l
            LEFT JOIN users u ON u.id = l.actor_id
            """ + where + """
            ORDER BY l.created_at DESC, l.id DESC
            LIMIT %s
            """,
            params + (int(limit),)
        )

    def count_logs(self, user: str = "", date: str = "") -> int:
        where, params = self._where(user, date)
        row = self.db.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM audit_logs l
            LEFT JOIN users u ON u.id = l.actor_id
            """ + where,
            params
        )

        return int(row["total"]) if row else 0
    