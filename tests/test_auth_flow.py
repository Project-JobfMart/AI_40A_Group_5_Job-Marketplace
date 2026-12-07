import pymysql
import pytest

import config
from app import create_app
from app import database as app_database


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


def csrf_token(client):
    client.get("/register")
    with client.session_transaction() as session:
        return session["csrf_token"]


def test_job_seeker_can_register_and_log_in(client):
    token = csrf_token(client)
    registration = client.post(
        "/register",
        data={
            "csrf_token": token,
            "role": "candidate",
            "name": "New User",
            "company_name": "",
            "email": "new.user@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "accepted_terms": "yes",
        },
    )
    assert registration.status_code == 302
    assert registration.headers["Location"].endswith("/login")

    login = client.post(
        "/login",
        data={
            "csrf_token": token,
            "role": "job_seeker",
            "email": "new.user@example.com",
            "password": "SecurePass123",
        },
    )
    assert login.status_code == 302
    assert login.headers["Location"].endswith("/dashboard")

    with client.session_transaction() as session:
        assert session["role"] == "job_seeker"

    assert client.get("/job-seeker/skills").status_code == 200
