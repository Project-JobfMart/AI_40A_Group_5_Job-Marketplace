"""Base OOP Model class preserved from GitHub repository architecture."""

import re
from typing import Any, Dict, List, Optional

from app.database import Database

_SAFE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SAFE_ORDER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*( (ASC|DESC))?$", re.IGNORECASE)


class BaseModel:
    """Shared parameterized CRUD base class for OOP database models."""

    table_name: Optional[str] = None

    def __init__(self, db: Database) -> None:
        self.db = db

    def _validated_table(self) -> str:
        if not self.table_name or not _SAFE_NAME.match(self.table_name):
            raise ValueError(f"Invalid table_name: {self.table_name!r}")
        return self.table_name

    def find_all(self, order_by: str = "id") -> List[Dict[str, Any]]:
        table = self._validated_table()
        if not _SAFE_ORDER.match(order_by):
            raise ValueError("Invalid order_by")
        return self.db.fetch_all(f"SELECT * FROM {table} ORDER BY {order_by}")

    def find_by_id(self, record_id: int) -> Optional[Dict[str, Any]]:
        table = self._validated_table()
        return self.db.fetch_one(f"SELECT * FROM {table} WHERE id = %s", (int(record_id),))

    def find_by(self, column: str, value: Any) -> Optional[Dict[str, Any]]:
        table = self._validated_table()
        if not _SAFE_NAME.match(column):
            raise ValueError("Invalid column")
        return self.db.fetch_one(f"SELECT * FROM {table} WHERE {column} = %s", (value,))

    def count_all(self) -> int:
        table = self._validated_table()
        row = self.db.fetch_one(f"SELECT COUNT(*) AS total FROM {table}")
        return int(row["total"]) if row else 0

    def delete_by_id(self, record_id: int) -> int:
        table = self._validated_table()
        return self.db.execute(f"DELETE FROM {table} WHERE id = %s", (int(record_id),))
