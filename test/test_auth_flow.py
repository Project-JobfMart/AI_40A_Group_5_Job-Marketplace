import pytest

from app import create_app
from app.controllers.auth import verification_repository
from app.models.user import User


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_DATABASE", str(tmp_path / "test.db"))
    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_password_change_route_works_after_login(client):
    User.create(
        name="Test User",
        email="test@example.com",
        password="ValidPass123",
        role="candidate",
    )
    verification_repository.mark_email_verified(
        User.find_by_email("test@example.com")["id"]
    )
    client.get("/login")
    with client.session_transaction() as session:
        csrf_token = session["csrf_token"]

    failed_login = client.post(
        "/login",
        data={
            "csrf_token": csrf_token,
            "role": "job_seeker",
            "email": "test@example.com",
            "password": "wrong-password",
        },
    )
    assert failed_login.status_code == 401
    with client.session_transaction() as session:
        assert "user_id" not in session

    login = client.post(
        "/login",
        data={
            "csrf_token": csrf_token,
            "role": "job_seeker",
            "email": "test@example.com",
            "password": "ValidPass123",
        },
    )
    assert login.status_code == 302
    assert login.headers["Location"].endswith("/dashboard")

    assert client.get("/change-password").status_code == 200
    with client.session_transaction() as session:
        csrf_token = session["csrf_token"]

    change_password = client.post(
        "/change-password",
        data={
            "csrf_token": csrf_token,
            "current_password": "ValidPass123",
            "new_password": "AnotherPass123",
            "confirm_new_password": "AnotherPass123",
        },
    )
    assert change_password.status_code == 302
    user = User.find_by_email("test@example.com")
    assert User.check_password(user, "AnotherPass123")
