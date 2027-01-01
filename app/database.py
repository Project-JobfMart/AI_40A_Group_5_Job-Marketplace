"""PyMySQL Database wrapper for Jobmart Nepal (flask_crud)."""

from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple

from flask import g, has_app_context

try:
    import pymysql
    from pymysql.cursors import DictCursor
except ImportError:  # Allows pure unit tests with FakeDatabase without PyMySQL installed
    pymysql = None  # type: ignore[assignment]
    DictCursor = None  # type: ignore[assignment]


class Database:
    """Lightweight, parameterized MySQL wrapper using PyMySQL."""

    _CONNECTION_KEY = "_jobmart_database_connection"
    _TRANSACTION_DEPTH_KEY = "_jobmart_database_transaction_depth"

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
        """Reuse the request connection or open a fresh connection."""
        if pymysql is None:
            raise RuntimeError("PyMySQL is required for live MySQL connections. Run: pip install -r requirements.txt")
        if has_app_context() and hasattr(g, self._CONNECTION_KEY):
            return getattr(g, self._CONNECTION_KEY)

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
        connection = pymysql.connect(**connection_args)
        if has_app_context():
            setattr(g, self._CONNECTION_KEY, connection)
        return connection

    def close_connection(self) -> None:
        """Close the connection associated with the current request."""
        if not has_app_context() or not hasattr(g, self._CONNECTION_KEY):
            return
        connection = getattr(g, self._CONNECTION_KEY)
        delattr(g, self._CONNECTION_KEY)
        connection.close()

    @contextmanager
    def transaction(self):
        """Context manager that commits on success and rolls back on exception."""
        conn = self.connect()
        owns_connection = not has_app_context()
        nested = has_app_context() and getattr(g, self._TRANSACTION_DEPTH_KEY, 0) > 0
        if has_app_context():
            setattr(g, self._TRANSACTION_DEPTH_KEY, getattr(g, self._TRANSACTION_DEPTH_KEY, 0) + 1)
        try:
            with conn.cursor() as cursor:
                yield cursor
            if not nested:
                conn.commit()
        except Exception:
            if not nested:
                conn.rollback()
            raise
        finally:
            if has_app_context():
                depth = getattr(g, self._TRANSACTION_DEPTH_KEY, 1) - 1
                if depth:
                    setattr(g, self._TRANSACTION_DEPTH_KEY, depth)
                else:
                    delattr(g, self._TRANSACTION_DEPTH_KEY)
            if owns_connection:
                conn.close()

    def fetch_one(self, query: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
        """Execute a parameterized SELECT and return a single row dict or None."""
        conn = self.connect()
        owns_connection = not has_app_context()
        try:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchone()
        finally:
            if owns_connection:
                conn.close()

    def fetch_all(self, query: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        """Execute a parameterized SELECT and return all matching row dicts."""
        conn = self.connect()
        owns_connection = not has_app_context()
        try:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return list(cursor.fetchall())
        finally:
            if owns_connection:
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
