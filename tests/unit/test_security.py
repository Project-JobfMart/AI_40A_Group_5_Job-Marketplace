"""Access control, redirect safety and response headers."""

from unittest.mock import MagicMock

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.auth import admin_required, login_required


def _app(user=None):
    db = MagicMock()
    db.fetch_one.return_value = user
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False}, db_override=db)

    @app.route("/api/_private")
    @login_required
    def _private():
        return "ok"

    @app.route("/api/_admin")
    @admin_required
    def _admin():
        return "ok"

    return app


def test_anonymous_request_is_rejected():
    assert _app().test_client().get("/api/_private").status_code == 401


@pytest.mark.parametrize("role, status", [("seeker", 403), ("admin", 200)])
def test_admin_route_checks_role(role, status):
    client = _app({"id": 1, "role": role, "active": 1}).test_client()
    with client.session_transaction() as session:
        session["user_id"] = 1
    assert client.get("/api/_admin").status_code == status


@pytest.mark.parametrize("target", ["//evil.example", "/\\evil.example", "https://evil.example"])
def test_login_ignores_external_redirect(target):
    user = {
        "id": 1, "name": "A", "email": "a@example.com", "role": "seeker",
        "active": 1, "verified": 1, "password_hash": generate_password_hash("Secret123!"),
    }
    response = _app(user).test_client().post(
        "/login",
        query_string={"next": target},
        data={"email": "a@example.com", "password": "Secret123!"},
    )
    assert response.status_code == 302
    assert "evil.example" not in response.headers["Location"]


def test_security_headers_are_set():
    response = _app().test_client().get("/api/_private")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
