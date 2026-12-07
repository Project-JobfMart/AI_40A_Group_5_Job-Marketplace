import sqlite3

import pytest

from app import create_app
from app.controllers.auth import verification_repository
from app.controllers.auth import verification_controller
from app.models.user import User


@pytest.fixture
def sent_codes(monkeypatch):
    codes = {}

    def fake_send_email(email, code, purpose):
        codes[(email, purpose)] = code
        return True

    monkeypatch.setattr(verification_controller, "send_email", fake_send_email)
    return codes


@pytest.fixture
def client(tmp_path, monkeypatch, sent_codes):
    monkeypatch.setenv("DATABASE_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_DATABASE", str(tmp_path / "test.db"))
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test-secret")
    with app.test_client() as test_client:
        yield test_client


def csrf_for(client, path):
    client.get(path)
    with client.session_transaction() as session:
        return session["csrf_token"]


def register_and_verify(client, sent_codes, email, role="candidate"):
    token = csrf_for(client, "/register")
    response = client.post(
        "/register",
        data={
            "csrf_token": token,
            "role": role,
            "name": "Test User",
            "company_name": "Test Company" if role == "employer" else "",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "accepted_terms": "yes",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/verify-email")

    client.get("/verify-email")
    with client.session_transaction() as session:
        verify_csrf = session["verify_csrf"]
    response = client.post(
        "/verify-email",
        json={"code": sent_codes[(email, "email_verification")]},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert response.status_code == 200


def login(client, email, password, role):
    return client.post(
        "/login",
        data={
            "csrf_token": csrf_for(client, "/login"),
            "email": email,
            "password": password,
            "role": role,
        },
    )


def test_reset_password_sends_one_time_code_and_replaces_password(client, sent_codes):
    email = "reset.user@example.com"
    register_and_verify(client, sent_codes, email)

    token = csrf_for(client, "/reset-password")
    request_code = client.post(
        "/reset-password",
        data={"csrf_token": token, "email": email, "action": "send_code"},
    )
    assert request_code.status_code == 200
    code = sent_codes[(email, "password_reset")]

    reset = client.post(
        "/reset-password",
        data={
            "csrf_token": token,
            "email": email,
            "code": code,
            "new_password": "NewSecurePass456",
            "confirm_password": "NewSecurePass456",
            "action": "reset",
        },
    )
    assert reset.status_code == 302
    assert reset.headers["Location"].endswith("/login")

    reused_code = client.post(
        "/reset-password",
        data={
            "csrf_token": csrf_for(client, "/reset-password"),
            "email": email,
            "code": code,
            "new_password": "AnotherSecure789",
            "confirm_password": "AnotherSecure789",
            "action": "reset",
        },
    )
    assert reused_code.status_code == 422
    assert login(client, email, "SecurePass123", "job_seeker").status_code == 401
    assert login(client, email, "NewSecurePass456", "job_seeker").status_code == 302


def test_email_verification_limits_failed_code_attempts(client, sent_codes):
    email = "attempts.user@example.com"
    registration = client.post(
        "/register",
        data={
            "csrf_token": csrf_for(client, "/register"),
            "role": "candidate",
            "name": "Attempts User",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "accepted_terms": "yes",
        },
    )
    assert registration.status_code == 302
    client.get("/verify-email")
    with client.session_transaction() as session:
        verify_csrf = session["verify_csrf"]

    code = sent_codes[(email, "email_verification")]
    wrong_code = f"{(int(code) + 1) % 1_000_000:06d}"
    for _ in range(verification_controller.MAX_ATTEMPTS):
        response = client.post(
            "/verify-email",
            json={"code": wrong_code},
            headers={"X-Verify-CSRF": verify_csrf},
        )
        assert response.status_code == 400

    blocked = client.post(
        "/verify-email",
        json={"code": code},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert blocked.status_code == 400
    assert blocked.get_json()["error"] == "Too many attempts. Request a new code."
    assert login(client, email, "SecurePass123", "job_seeker").status_code == 403


def test_expired_email_verification_code_is_rejected(client, sent_codes, monkeypatch):
    email = "expired.user@example.com"
    response = client.post(
        "/register",
        data={
            "csrf_token": csrf_for(client, "/register"),
            "role": "candidate",
            "name": "Expired User",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "accepted_terms": "yes",
        },
    )
    assert response.status_code == 302
    client.get("/verify-email")
    with client.session_transaction() as session:
        verify_csrf = session["verify_csrf"]

    record = verification_repository.find_code_for_email(
        email, verification_controller.EMAIL_VERIFICATION
    )
    monkeypatch.setattr(
        verification_controller.time,
        "time",
        lambda: int(record["expires_at"]) + 1,
    )
    expired = client.post(
        "/verify-email",
        json={"code": sent_codes[(email, "email_verification")]},
        headers={"X-Verify-CSRF": verify_csrf},
    )
    assert expired.status_code == 400
    assert expired.get_json()["error"] == "This code has expired. Request a new one."


def test_change_password_requires_current_password(client, sent_codes):
    email = "change.user@example.com"
    register_and_verify(client, sent_codes, email)
    assert login(client, email, "SecurePass123", "job_seeker").status_code == 302

    token = csrf_for(client, "/change-password")
    invalid = client.post(
        "/change-password",
        data={
            "csrf_token": token,
            "current_password": "WrongPassword123",
            "new_password": "ChangedPass456",
            "confirm_new_password": "ChangedPass456",
        },
    )
    assert invalid.status_code == 422

    changed = client.post(
        "/change-password",
        data={
            "csrf_token": token,
            "current_password": "SecurePass123",
            "new_password": "ChangedPass456",
            "confirm_new_password": "ChangedPass456",
        },
    )
    assert changed.status_code == 302
    assert login(client, email, "SecurePass123", "job_seeker").status_code == 401
    assert login(client, email, "ChangedPass456", "job_seeker").status_code == 302


def test_real_dashboard_routes_enforce_account_roles(client, sent_codes):
    register_and_verify(client, sent_codes, "seeker@example.com")
    register_and_verify(client, sent_codes, "employer@example.com", role="employer")
    User.create(
        name="Admin User",
        email="admin@example.com",
        password="AdminSecure123",
        role="administrator",
    )
    admin = User.find_by_email("admin@example.com")
    verification_repository.mark_email_verified(admin["id"])

    cases = (
        ("seeker@example.com", "SecurePass123", "job_seeker",
         "/job-seeker/dashboard", "/employer/dashboard"),
        ("employer@example.com", "SecurePass123", "employer",
         "/employer/dashboard", "/job-seeker/dashboard"),
        ("admin@example.com", "AdminSecure123", "administrator",
         "/administrator/dashboard", "/employer/dashboard"),
    )
    for email, password, role, allowed, denied in cases:
        assert login(client, email, password, role).status_code == 302
        assert client.get("/dashboard").headers["Location"].endswith(allowed)
        assert client.get(allowed).status_code == 200
        assert client.get(denied).status_code == 403


def test_existing_accounts_are_preserved_as_verified_during_schema_upgrade(
    tmp_path, monkeypatch
):
    database_path = tmp_path / "legacy.db"
    connection = sqlite3.connect(database_path)
    connection.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(254) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'candidate',
            company_name VARCHAR(120) NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.execute(
        "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
        ("Existing User", "existing@example.com", "hashed", "candidate"),
    )
    connection.commit()
    connection.close()

    monkeypatch.setenv("DATABASE_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_DATABASE", str(database_path))
    create_app()

    assert User.find_by_email("existing@example.com")["is_verified"] == 1
