from unittest.mock import patch

from flask import Flask

from app.database import Database


class FakeConnection:
    def __init__(self):
        self.closed = False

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
