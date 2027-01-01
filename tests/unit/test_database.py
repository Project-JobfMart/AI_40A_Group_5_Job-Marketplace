from unittest.mock import patch

import pytest
import pytest
from flask import Flask

from app.database import Database


def test_connect_uses_configured_password_without_retry():
    database = Database("localhost", "root", "configured-password", "jobmart")
    error = RuntimeError("access denied")

    with patch("app.database.pymysql") as pymysql:
        pymysql.connect.side_effect = error

        with pytest.raises(RuntimeError) as raised:
            database.connect()

    assert raised.value is error
    pymysql.connect.assert_called_once()
    connection_args = pymysql.connect.call_args.kwargs
    assert connection_args["host"] == "localhost"
    assert connection_args["user"] == "root"
    assert connection_args["password"] == "configured-password"
    assert connection_args["database"] == "jobmart"
    assert connection_args["port"] == 3306
    assert connection_args["autocommit"] is False


class FakeConnection:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class TransactionCursor:
    def __init__(self, connection):
        self.connection = connection
        self.lastrowid = 0
        self.rowcount = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params):
        if params[0] == "fail":
            raise RuntimeError("write failed")
        self.connection.writes.append(params[0])
        self.lastrowid = len(self.connection.writes)
        self.rowcount = 1


class TransactionConnection:
    def __init__(self):
        self.writes = []
        self.commit_count = 0
        self.rollback_count = 0
        self.closed = False

    def cursor(self):
        return TransactionCursor(self)

    def commit(self):
        self.commit_count += 1

    def rollback(self):
        self.rollback_count += 1
        self.writes.clear()

    def close(self):
        self.closed = True


def test_connect_reuses_connection_for_one_request():
    app = Flask(__name__)
    database = Database("localhost", "root", "password", "jobmart")
    connection = FakeConnection()

    with patch("app.database.pymysql") as pymysql:
        pymysql.connect.return_value = connection
        with app.app_context():
            assert database.connect() is connection
            assert database.connect() is connection

        assert pymysql.connect.call_count == 1


def test_close_connection_closes_request_connection():
    app = Flask(__name__)
    database = Database("localhost", "root", "password", "jobmart")
    connection = FakeConnection()

    with patch("app.database.pymysql") as pymysql:
        pymysql.connect.return_value = connection
        with app.app_context():
            database.connect()
            database.close_connection()

    assert connection.closed is True
    assert pymysql.connect.call_count == 1


def test_failed_multi_step_write_rolls_back_shared_request_connection():
    app = Flask(__name__)
    database = Database("localhost", "root", "password", "jobmart")
    connection = TransactionConnection()

    with patch("app.database.pymysql") as pymysql:
        pymysql.connect.return_value = connection
        with app.app_context():
            with pytest.raises(RuntimeError, match="write failed"):
                with database.transaction():
                    database.execute("INSERT INTO events VALUES (%s)", ("first",))
                    database.execute("INSERT INTO events VALUES (%s)", ("fail",))

            assert connection.writes == []
            assert connection.rollback_count == 1
            assert connection.commit_count == 0

            database.close_connection()

    assert connection.closed is True
