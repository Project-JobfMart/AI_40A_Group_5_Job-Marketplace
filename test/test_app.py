import pytest
import pymysql

import config
from app import database as app_database
from app import create_app
from app.models.user import User


def mysql_unavailable(**kwargs):
    raise pymysql.OperationalError("SQLite test")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        config, "SQLITE_DATABASE", str(tmp_path / "test.db"), raising=False
    )
    monkeypatch.setattr(app_database.pymysql, "connect", mysql_unavailable)
    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def csrf(client):
    client.get("/register")
    with client.session_transaction() as session:
        return session["csrf_token"]


def test_registration_login_and_change_password(client):
    token = csrf(client)
    response = client.post(
        "/register",
        data={
            "csrf_token": token,
            "role": "candidate",
            "name": "Test User",
            "company_name": "",
            "email": "test@example.com",
            "password": "ValidPass123",
            "confirm_password": "ValidPass123",
            "accepted_terms": "yes",
        },
    )
    assert response.status_code == 302
    assert User.find_by_email("test@example.com") is not None

    response = client.post(
        "/login",
        data={
            "csrf_token": token,
            "email": "test@example.com",
            "password": "ValidPass123",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/change-password")

    response = client.post(
        "/change-password",
        data={
            "csrf_token": token,
            "current_password": "ValidPass123",
            "new_password": "AnotherPass123",
            "confirm_new_password": "AnotherPass123",
        },
    )
    assert response.status_code == 302

    user = User.find_by_email("test@example.com")
    assert User.check_password(user, "AnotherPass123")
