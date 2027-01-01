from unittest.mock import patch

import pytest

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
