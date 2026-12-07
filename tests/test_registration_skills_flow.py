import pytest

from app import create_app
from app.controllers.auth import verification_controller
from app.models.user import User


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
    monkeypatch.setenv("DATABASE_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_DATABASE", str(tmp_path / "test.db"))
    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def csrf_token(client):
    client.get("/register")
    with client.session_transaction() as session:
        return session["csrf_token"]


def test_job_seeker_can_register_verify_log_in_and_open_skills(client, sent_codes):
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
    assert User.find_by_email("new.user@example.com") is not None

    client.get("/verify-email")
    with client.session_transaction() as session:
        verify_csrf = session["verify_csrf"]
    verification = client.post(
        "/verify-email",
        json={"code": sent_codes[("new.user@example.com", "email_verification")]},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert verification.status_code == 200

    login = client.post(
        "/login",
        data={
            "csrf_token": csrf_token(client),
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
