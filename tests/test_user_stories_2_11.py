from pathlib import Path

import pytest
from flask import Flask, session

from app.controllers.auth_controller import AuthController
from app.models.user import User
from app.routes.auth.auth import auth_bp
from app.routes.job_routes import JobRoutes
from app.routes.applicant_routes import ApplicantRoutes


ROOT = Path(__file__).resolve().parents[1]


class FakeJobs:
    def __init__(self):
        self.rows = {
            1: {
                "id": 1,
                "employer_id": 7,
                "title": "My role",
                "description": "Description",
                "location": "Kathmandu",
                "job_type": "Full-time",
                "experience_required": 2,
                "education": "",
                "skills_required": "",
                "salary_range": "",
                "status": "open",
                "created_at": None,
            },
            2: {
                "id": 2,
                "employer_id": 8,
                "title": "Another employer's role",
                "description": "Private",
                "location": "Pokhara",
                "job_type": "Contract",
                "experience_required": 0,
                "education": "",
                "skills_required": "",
                "salary_range": "",
                "status": "open",
                "created_at": None,
            },
        }

    def find_by_employer(self, employer_id):
        return [job for job in self.rows.values() if job["employer_id"] == employer_id]

    def find_owned(self, job_id, employer_id):
        job = self.rows.get(job_id)
        return job if job and job["employer_id"] == employer_id else None

    def update_owned(self, job_id, employer_id, data):
        job = self.find_owned(job_id, employer_id)
        if job:
            job.update(data)

    def set_status(self, job_id, employer_id, status):
        job = self.find_owned(job_id, employer_id)
        if job:
            job["status"] = status

    def delete_owned(self, job_id, employer_id):
        if self.find_owned(job_id, employer_id):
            del self.rows[job_id]


class FakeCompany:
    def find_by_user(self, user_id):
        return {"user_id": user_id, "company_name": "Test Company"}


@pytest.fixture
def client(monkeypatch):
    jobs = FakeJobs()
    app = Flask(
        __name__,
        template_folder=str(ROOT / "app" / "templates"),
        static_folder=str(ROOT / "app" / "static"),
    )
    app.secret_key = "test-secret"
    app.config["TESTING"] = True
    app.register_blueprint(auth_bp)

    job_routes = JobRoutes()
    job_routes.controller.job_model = jobs
    job_routes.controller.company_model = FakeCompany()
    app.register_blueprint(job_routes.register())
    app.register_blueprint(ApplicantRoutes().register())

    with app.test_client() as test_client:
        test_client.jobs = jobs
        yield test_client


def set_session(client, **values):
    with client.session_transaction() as user_session:
        user_session["csrf_token"] = "test-token"
        user_session.update(values)


def post_form(client, url, data=None, **kwargs):
    values = dict(data or {})
    values["csrf_token"] = "test-token"
    return client.post(url, data=values, **kwargs)


def test_registration_creates_pending_account_and_sends_verification_link(
    client, monkeypatch
):
    sent = []
    saved = {}
    monkeypatch.setattr(User, "email_exists", lambda email: False)
    monkeypatch.setattr(User, "create", lambda **values: 41)
    monkeypatch.setattr(
        User,
        "set_verify_token",
        lambda user_id, token: saved.update(user_id=user_id, token=token),
    )
    monkeypatch.setattr(
        "app.controllers.auth_controller.Mailer.send",
        lambda *message: sent.append(message),
    )

    response = post_form(
        client,
        "/register",
        {
            "role": "candidate",
            "name": "Test Candidate",
            "email": "candidate@example.com",
            "password": "StrongPass9",
            "confirm_password": "StrongPass9",
            "accepted_terms": "yes",
        },
    )

    assert response.status_code == 200
    assert b"Check Your Email" in response.data
    assert saved["user_id"] == 41
    assert sent[0][0] == "candidate@example.com"
    assert saved["token"] in sent[0][2]
    assert "/verify-email/" in sent[0][2]


def test_verification_link_is_one_use_and_reports_invalid_tokens(client, monkeypatch):
    checked = []

    def verify(token):
        checked.append(token)
        return token == "valid-token"

    monkeypatch.setattr(User, "verify_by_token", verify)

    response = client.get("/verify-email/valid-token")
    assert response.status_code == 200
    assert b"Email Verified" in response.data

    response = client.get("/verify-email/invalid-token")
    assert response.status_code == 200
    assert b"Verification Failed" in response.data
    assert checked == ["valid-token", "invalid-token"]


def test_unverified_account_cannot_log_in(client, monkeypatch):
    monkeypatch.setattr(
        User,
        "find_by_email",
        lambda email: {
            "id": 5,
            "name": "Test Candidate",
            "email": email,
            "role": "candidate",
            "email_verified": 0,
        },
    )
    monkeypatch.setattr(User, "check_password", lambda user, password: True)
    set_session(client)

    response = post_form(
        client,
        "/login",
        {
            "email": "candidate@example.com",
            "role": "candidate",
            "password": "StrongPass9",
        },
    )

    assert response.status_code == 200
    assert b"Please verify your email before signing in." in response.data
    with client.session_transaction() as user_session:
        assert "user_id" not in user_session


def test_resend_verification_uses_generic_confirmation(client, monkeypatch):
    sent = []
    tokens = []
    monkeypatch.setattr(
        User,
        "find_by_email",
        lambda email: {
            "id": 5,
            "name": "Test Candidate",
            "email": email,
            "email_verified": 0,
        },
    )
    monkeypatch.setattr(
        User, "set_verify_token", lambda user_id, token: tokens.append(token)
    )
    monkeypatch.setattr(
        "app.controllers.auth_controller.Mailer.send",
        lambda *message: sent.append(message),
    )
    set_session(client)

    response = post_form(
        client, "/resend-verification", {"email": "candidate@example.com"}
    )

    assert response.status_code == 302
    assert len(tokens) == 1
    assert tokens[0] in sent[0][2]
    response = client.get(response.headers["Location"])
    assert b"If your account needs verification" in response.data


def test_employer_postings_only_show_their_own_jobs(client):
    set_session(client, user_id=7, role="employer")

    response = client.get("/employer/jobs")

    assert response.status_code == 200
    assert b"My role" in response.data
    assert b"Another employer&#39;s role" not in response.data


@pytest.mark.parametrize(
    "url,form",
    [
        ("/employer/jobs/status/2", {"status": "closed"}),
        ("/employer/jobs/delete/2", {}),
    ],
)
def test_employer_cannot_change_or_delete_another_employers_job(
    client, url, form
):
    set_session(client, user_id=7, role="employer")
    original = dict(client.jobs.rows[2])

    response = post_form(client, url, form)

    assert response.status_code == 302
    assert client.jobs.rows[2] == original


def test_employer_can_edit_close_reopen_and_delete_own_job(client):
    set_session(client, user_id=7, role="employer")

    response = post_form(
        client,
        "/employer/jobs/edit/1",
        {
            "title": "Updated role",
            "description": "Updated description",
            "location": "Lalitpur",
            "job_type": "Full-time",
            "experience_required": "3",
            "education": "",
            "skills_required": "Python",
            "salary_range": "",
        },
    )
    assert response.status_code == 302
    assert client.jobs.rows[1]["title"] == "Updated role"

    response = post_form(client, "/employer/jobs/status/1", {"status": "closed"})
    assert response.status_code == 302
    assert client.jobs.rows[1]["status"] == "closed"

    post_form(client, "/employer/jobs/status/1", {"status": "open"})
    assert client.jobs.rows[1]["status"] == "open"

    response = post_form(client, "/employer/jobs/delete/1")
    assert response.status_code == 302
    assert 1 not in client.jobs.rows


def test_invalid_job_status_does_not_change_posting(client):
    set_session(client, user_id=7, role="employer")

    response = post_form(
        client, "/employer/jobs/status/1", {"status": "published"}
    )

    assert response.status_code == 302
    assert client.jobs.rows[1]["status"] == "open"
