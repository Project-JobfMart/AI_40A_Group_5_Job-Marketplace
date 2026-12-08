import re

from app.database import Database

_SAFE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SAFE_ORDER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*( (ASC|DESC))?$", re.IGNORECASE)


class BaseModel:
    table_name = None

    def __init__(self):
        self.db = Database()

    @classmethod
    def _fetch_one(cls, query, params=None):
        return Database().fetch_one(query, params)

    @classmethod
    def _fetch_all(cls, query, params=None):
        return Database().fetch_all(query, params)

    @classmethod
    def _execute(cls, query, params=None):
        return Database().execute(query, params)

    def find_all(self, order_by="id"):
        if not _SAFE_ORDER.match(order_by):
            raise ValueError("Invalid order_by")
        return self.db.fetch_all(f"SELECT * FROM {self.table_name} ORDER BY {order_by}")

    def find_by_id(self, record_id):
        return self.db.fetch_one(
            f"SELECT * FROM {self.table_name} WHERE id = %s", (record_id,)
        )

    def find_by(self, column, value):
        if not _SAFE_NAME.match(column):
            raise ValueError("Invalid column")
        return self.db.fetch_one(
            f"SELECT * FROM {self.table_name} WHERE {column} = %s", (value,)
        )

    def count_all(self):
        row = self.db.fetch_one(f"SELECT COUNT(*) AS total FROM {self.table_name}")
        return row["total"]

    def delete_by_id(self, record_id):
        self.db.execute(f"DELETE FROM {self.table_name} WHERE id = %s", (record_id,))
