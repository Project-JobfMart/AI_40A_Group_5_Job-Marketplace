"""Database operations for administrator alerts."""

from app.models.base_model import BaseModel


class AlertModel(BaseModel):
    table_name = "admin_alerts"

    COLUMNS = "id, title, message, category, priority, link, is_read, created_at"

    def create(self, title, message, category, priority, link=None, dedupe_key=None):
        return self.db.execute(
            """
            INSERT INTO admin_alerts
                (title, message, category, priority, link, dedupe_key)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE id = id
            """,
            (title, message, category, priority, link, dedupe_key),
        )

    @staticmethod
    def _where(status="", priority="", category="", q=""):
        clauses, params = [], []
        if status in ("read", "unread"):
            clauses.append("is_read = %s")
            params.append(1 if status == "read" else 0)
        if priority:
            clauses.append("priority = %s")
            params.append(priority)
        if category:
            clauses.append("category = %s")
            params.append(category)
        if q:
            escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            clauses.append("(title LIKE %s OR message LIKE %s)")
            params.extend([f"%{escaped}%"] * 2)
        sql = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return sql, params

    def count(self, **filters) -> int:
        where, params = self._where(**filters)
        row = self.db.fetch_one(
            "SELECT COUNT(*) AS n FROM admin_alerts" + where, tuple(params)
        )
        return int(row["n"]) if row else 0

    def search(self, limit, offset, **filters):
        where, params = self._where(**filters)
        return self.db.fetch_all(
            f"SELECT {self.COLUMNS} FROM admin_alerts{where}"
            " ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
            tuple(params) + (int(limit), int(offset)),
        )

    def stats(self):
        row = self.db.fetch_one(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(is_read = 0), 0) AS unread,
                   COALESCE(SUM(priority = 'high'), 0) AS high,
                   COALESCE(SUM(created_at >= NOW() - INTERVAL 7 DAY), 0) AS recent
            FROM admin_alerts
            """,
            (),
        ) or {}
        return {k: int(row.get(k) or 0) for k in ("total", "unread", "high", "recent")}

    def find(self, alert_id):
        return self.db.fetch_one(
            f"SELECT {self.COLUMNS} FROM admin_alerts WHERE id = %s",
            (int(alert_id),),
        )

    def mark_read(self, alert_id):
        return self.db.execute(
            "UPDATE admin_alerts SET is_read = 1 WHERE id = %s", (int(alert_id),)
        )

    def mark_all_read(self):
        return self.db.execute(
            "UPDATE admin_alerts SET is_read = 1 WHERE is_read = 0", ()
        )

    def delete(self, alert_id):
        return self.db.execute(
            "DELETE FROM admin_alerts WHERE id = %s", (int(alert_id),)
        )

    def clear_read(self):
        return self.db.execute("DELETE FROM admin_alerts WHERE is_read = 1", ())