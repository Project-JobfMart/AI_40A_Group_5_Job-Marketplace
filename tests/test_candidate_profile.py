"""Tests for the candidate profile feature (TDD + BDD style, one file)."""

import pytest
from flask import Blueprint, Flask

from app.controllers import candidate_profile_controller as controller
from app.models import candidate_profile as store
from app.routes.candidate_profile import candidate_profile_bp


VALID = {
    "headline": "Frontend Developer",
    "education": "Bachelor in Computer Science",
    "experience": "2 years of software development experience",
    "location": "Kathmandu",
    "preferences": "Full-time, Remote"
}


@pytest.fixture
def db(monkeypatch):
    """In-memory stand-in for the database."""
    rows = {}

    monkeypatch.setattr(
        store, "get_by_user",
        lambda uid: rows.get(uid)
    )

    monkeypatch.setattr(
        store, "save",
        lambda uid, data: rows.__setitem__(uid, dict(data))
    )

    return rows


@pytest.fixture
def client(db):
    import app as package

    flask_app = Flask(
        "app",
        root_path=list(package.__path__)[0]
    )

    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="test"
    )

    auth = Blueprint("auth", __name__)
    auth.add_url_rule(
        "/login",
        "login",
        lambda: "login"
    )

    flask_app.register_blueprint(auth)
    flask_app.register_blueprint(candidate_profile_bp)

    return flask_app.test_client()


def login(client, role="job_seeker", user_id=1):
    with client.session_transaction() as s:
        s["user_id"], s["role"] = user_id, role


def csrf_for(client):
    client.get("/job-seeker/candidate-profile")

    with client.session_transaction() as s:
        return s["candidate_csrf"]


def put(client, data, token=None):
    token = token if token is not None else csrf_for(client)

    return client.put(
        "/api/candidate-profile",
        json=data,
        headers={"X-CSRF-Token": token}
    )


# ============================================================
# TDD: Validation
# ============================================================

def test_valid_data_has_no_errors():
    clean, errors = controller.validate(VALID)

    assert errors == {}
    assert clean["headline"] == "Frontend Developer"


@pytest.mark.parametrize(
    "field",
    ["headline", "education", "experience", "location", "preferences"]
)
def test_required_fields(field):
    _, errors = controller.validate({
        **VALID,
        field: "   "
    })

    assert field in errors


def test_empty_profile_rejected():
    _, errors = controller.validate({})

    assert errors != {}


def test_invalid_headline_too_long():
    _, errors = controller.validate({
        **VALID,
        "headline": "x" * 201
    })

    assert "headline" in errors


def test_invalid_location_rejected():
    _, errors = controller.validate({
        **VALID,
        "location": "   "
    })

    assert "location" in errors


def test_invalid_education_rejected():
    _, errors = controller.validate({
        **VALID,
        "education": ""
    })

    assert "education" in errors


def test_invalid_experience_rejected():
    _, errors = controller.validate({
        **VALID,
        "experience": ""
    })

    assert "experience" in errors


def test_invalid_preferences_rejected():
    _, errors = controller.validate({
        **VALID,
        "preferences": ""
    })

    assert "preferences" in errors


def test_profile_completeness():
    profile = {
        "headline": "Frontend Developer",
        "education": "Bachelor in IT",
        "experience": "2 years",
        "location": "",
        "preferences": ""
    }

    assert controller.calculate_completeness(profile) == 60


def test_complete_profile_percentage():
    assert controller.calculate_completeness(VALID) == 100


def test_empty_profile_completeness():
    assert controller.calculate_completeness({}) == 0


# ============================================================
# TDD: Access Rules
# ============================================================

def test_visitor_redirected_from_page(client):
    response = client.get("/job-seeker/candidate-profile")

    assert response.location.endswith("/login")


def test_visitor_gets_401_on_api(client):
    response = client.put(
        "/api/candidate-profile",
        json=VALID
    )

    assert response.status_code == 401


@pytest.mark.parametrize("role", ["employer", "admin"])
def test_other_roles_get_403(client, role):
    login(client, role)

    assert client.get(
        "/job-seeker/candidate-profile"
    ).status_code == 403

    assert client.put(
        "/api/candidate-profile",
        json=VALID
    ).status_code == 403


def test_missing_csrf_rejected(client):
    login(client)
    csrf_for(client)

    response = put(
        client,
        VALID,
        token="wrong"
    )

    assert response.status_code == 400


def test_invalid_data_returns_422_and_saves_nothing(client, db):
    login(client)

    response = put(client, {
        **VALID,
        "headline": ""
    })

    assert response.status_code == 422
    assert "headline" in response.get_json()["errors"]
    assert db == {}


# ============================================================
# TDD: Profile Editing and Data Management
# ============================================================

def test_profile_saved_for_correct_user(client, db):
    login(client, user_id=1)

    response = put(client, VALID)

    assert response.status_code == 200
    assert db[1]["headline"] == "Frontend Developer"


def test_profile_update_preserves_other_fields(client, db):
    login(client)

    put(client, VALID)

    updated = {
        **VALID,
        "location": "Pokhara"
    }

    response = put(client, updated)

    assert response.status_code == 200
    assert db[1]["location"] == "Pokhara"
    assert db[1]["headline"] == "Frontend Developer"


def test_profile_data_is_separated_by_user(client, db):
    login(client, user_id=1)
    put(client, VALID)

    login(client, user_id=2)

    assert controller.get_candidate_for_user(2) is None


# ============================================================
# BDD: Candidate Profile Feature
# ============================================================

class TestFeatureCandidateProfile:
    """
    Feature:
    As a job seeker, I want to create and edit my profile
    so that I can describe my background and get matched
    with suitable jobs.
    """

    def test_scenario_job_seeker_opens_my_profile(self, client):

        login(client)

        response = client.get(
            "/job-seeker/candidate-profile"
        )

        assert response.status_code == 200
        assert "My Profile" in response.get_data(as_text=True)


    def test_scenario_job_seeker_creates_profile(self, client, db):

        login(client)

        response = put(client, VALID)

        assert response.status_code == 200
        assert db[1]["headline"] == "Frontend Developer"
        assert db[1]["education"] == "Bachelor in Computer Science"
        assert db[1]["location"] == "Kathmandu"


    def test_scenario_job_seeker_edits_profile_any_time(self, client, db):

        login(client)

        put(client, VALID)

        updated = {
            **VALID,
            "headline": "Senior Frontend Developer",
            "location": "Pokhara"
        }

        response = put(client, updated)

        assert response.status_code == 200
        assert db[1]["headline"] == "Senior Frontend Developer"
        assert db[1]["location"] == "Pokhara"


    def test_scenario_job_seeker_sees_profile_completeness(self, client, db):

        login(client)

        put(client, VALID)

        profile = controller.get_candidate_for_user(1)

        completeness = controller.calculate_completeness(profile)

        assert completeness == 100


    def test_scenario_incomplete_profile_shows_percentage(self, client, db):

        login(client)

        incomplete = {
            **VALID,
            "location": "",
            "preferences": ""
        }

        # Completeness is tested directly because incomplete
        # profiles may be rejected by the save validation.
        completeness = controller.calculate_completeness(incomplete)

        assert completeness == 60


    def test_scenario_job_seeker_updates_education(self, client, db):

        login(client)

        put(client, VALID)

        updated = {
            **VALID,
            "education": "Master in Computer Science"
        }

        put(client, updated)

        assert db[1]["education"] == "Master in Computer Science"


    def test_scenario_job_seeker_updates_experience(self, client, db):

        login(client)

        put(client, VALID)

        updated = {
            **VALID,
            "experience": "5 years of software development experience"
        }

        put(client, updated)

        assert db[1]["experience"].startswith("5 years")


    def test_scenario_job_seeker_updates_job_preferences(self, client, db):

        login(client)

        put(client, VALID)

        updated = {
            **VALID,
            "preferences": "Part-time, Hybrid"
        }

        put(client, updated)

        assert db[1]["preferences"] == "Part-time, Hybrid"


    def test_scenario_each_job_seeker_sees_only_their_own_profile(self, client, db):

        login(client, user_id=1)
        put(client, VALID)

        login(client, user_id=2)

        page = client.get(
            "/job-seeker/candidate-profile"
        ).get_data(as_text=True)

        assert "Frontend Developer" not in page


    def test_scenario_profile_information_persists(self, client, db):

        login(client)

        put(client, VALID)

        # Simulate logging out and logging in again.
        with client.session_transaction() as s:
            s.clear()

        login(client)

        page = client.get(
            "/job-seeker/candidate-profile"
        ).get_data(as_text=True)

        assert "Frontend Developer" in page
        assert "Kathmandu" in page


    def test_scenario_invalid_profile_is_not_saved(self, client, db):

        login(client)

        invalid = {
            **VALID,
            "headline": ""
        }

        response = put(client, invalid)

        assert response.status_code == 422
        assert db == {}