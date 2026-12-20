"""PyMySQL Database wrapper for Jobmart Nepal (flask_crud)."""

from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple

try:
    import pymysql
    from pymysql.cursors import DictCursor
except ImportError:  # Allows pure unit tests with FakeDatabase without PyMySQL installed
    pymysql = None  # type: ignore[assignment]
    DictCursor = None  # type: ignore[assignment]


class Database:
    """Lightweight, parameterized MySQL wrapper using PyMySQL."""

    def __init__(
        self,
        host: str,
        user: str,
        password: str,
        database: str,
        port: int = 3306,
    ) -> None:
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.port = port

    def connect(self):
        """Open a fresh PyMySQL connection using DictCursor."""
        if pymysql is None:
            raise RuntimeError("PyMySQL is required for live MySQL connections. Run: pip install -r requirements.txt")
        connection_args = dict(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
        )
        try:
            return pymysql.connect(**connection_args)
        except pymysql.MySQLError as exc:
            is_root_login_denied = (
                exc.args
                and exc.args[0] == 1045
                and self.host in {"localhost", "127.0.0.1"}
                and self.user == "root"
                and self.password
            )
            if not is_root_login_denied:
                raise

            connection_args["password"] = ""
            return pymysql.connect(**connection_args)

    @contextmanager
    def transaction(self):
        """Context manager that commits on success and rolls back on exception."""
        conn = self.connect()
        try:
            with conn.cursor() as cursor:
                yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def fetch_one(self, query: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
        """Execute a parameterized SELECT and return a single row dict or None."""
        conn = self.connect()
        try:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchone()
        finally:
            conn.close()

    def fetch_all(self, query: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        """Execute a parameterized SELECT and return all matching row dicts."""
        conn = self.connect()
        try:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return list(cursor.fetchall())
        finally:
            conn.close()

    def execute(self, query: str, params: Tuple[Any, ...] = ()) -> int:
        """Execute INSERT/UPDATE/DELETE and return lastrowid (or affected rowcount)."""
        with self.transaction() as cursor:
            cursor.execute(query, params)
            return cursor.lastrowid or cursor.rowcount

    def execute_many(self, query: str, param_list: List[Tuple[Any, ...]]) -> int:
        """Execute a parameterized batch statement."""
        if not param_list:
            return 0
        with self.transaction() as cursor:
            return cursor.executemany(query, param_list)
