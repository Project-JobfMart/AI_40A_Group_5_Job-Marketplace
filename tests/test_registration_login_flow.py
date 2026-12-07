import pymysql
import pytest

import config
from app import create_app
from app import database as app_database
from app.controllers.auth import verification_controller


def mysql_unavailable(**kwargs):
    raise pymysql.OperationalError("SQLite test")


@pytest.fixture()
def sent_codes(monkeypatch):
    codes = {}

    def fake_send_email(email, code, purpose):
        codes[(email, purpose)] = code
        return True

    monkeypatch.setattr(verification_controller, "send_email", fake_send_email)
    return codes


@pytest.fixture()
def client(tmp_path, monkeypatch, sent_codes):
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


def test_job_seeker_must_verify_before_login_then_can_access_skills(client, sent_codes):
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
    assert registration.headers["Location"].endswith("/verify-email")

    login_data = {
        "csrf_token": csrf_token(client),
        "role": "job_seeker",
        "email": "new.user@example.com",
        "password": "SecurePass123",
    }
    unverified_login = client.post("/login", data=login_data)
    assert unverified_login.status_code == 403

    client.get("/verify-email")
    with client.session_transaction() as session:
        verify_csrf = session["verify_csrf"]
    code = sent_codes[("new.user@example.com", "email_verification")]
    wrong_code = f"{(int(code) + 1) % 1_000_000:06d}"
    invalid_verification = client.post(
        "/verify-email",
        json={"code": wrong_code},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert invalid_verification.status_code == 400

    verification = client.post(
        "/verify-email",
        json={"code": code},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert verification.status_code == 200
    replayed_verification = client.post(
        "/verify-email",
        json={"code": code},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert replayed_verification.status_code == 400

    login = client.post(
        "/login",
        data=login_data,
    )
    assert login.status_code == 302
    assert login.headers["Location"].endswith("/dashboard")

    with client.session_transaction() as session:
        assert session["role"] == "job_seeker"

    assert client.get("/job-seeker/skills").status_code == 200
