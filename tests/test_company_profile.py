"""Tests for the company profile feature (TDD + BDD style, one file)."""
import pytest
from flask import Blueprint, Flask

from app.controllers import company_profile_controller as controller
from app.models import company_profile as store
from app.routes.company_profile import company_profile_bp

VALID = {"name": "Leapfrog Technology", "industry": "Information Technology",
         "size": "201-500", "location": "Kathmandu",
         "website": "https://www.lftechnology.com",
         "description": "A software engineering and AI consulting company."}


@pytest.fixture
def db(monkeypatch):
    """In-memory stand-in for the database."""
    rows = {}
    monkeypatch.setattr(store, "get_by_user", lambda uid: rows.get(uid))
    monkeypatch.setattr(store, "save", lambda uid, data: rows.__setitem__(uid, dict(data)))
    return rows


@pytest.fixture
def client(db):
    import app as package
    flask_app = Flask("app", root_path=list(package.__path__)[0])
    flask_app.config.update(TESTING=True, SECRET_KEY="test")
    auth = Blueprint("auth", __name__)
    auth.add_url_rule("/login", "login", lambda: "login")
    flask_app.register_blueprint(auth)
    flask_app.register_blueprint(company_profile_bp)
    return flask_app.test_client()


def login(client, role="employer", user_id=1):
    with client.session_transaction() as s:
        s["user_id"], s["role"] = user_id, role


def csrf_for(client):
    client.get("/employer/company-profile")
    with client.session_transaction() as s:
        return s["company_csrf"]


def put(client, data, token=None):
    token = token if token is not None else csrf_for(client)
    return client.put("/api/company-profile", json=data, headers={"X-CSRF-Token": token})


#TDD: validation
def test_valid_data_has_no_errors():
    clean, errors = controller.validate(VALID)
    assert errors == {} and clean["name"] == "Leapfrog Technology"


@pytest.mark.parametrize("field", ["name", "industry", "location", "description", "size"])
def test_required_fields(field):
    _, errors = controller.validate({**VALID, field: "   "})
    assert field in errors


def test_unknown_size_rejected():
    assert "size" in controller.validate({**VALID, "size": "huge"})[1]


@pytest.mark.parametrize("site", ["not a url", "javascript:alert(1)", "http://nodot"])
def test_bad_websites_rejected(site):
    assert "website" in controller.validate({**VALID, "website": site})[1]


def test_website_is_optional_and_gets_https():
    assert controller.validate({**VALID, "website": ""})[1] == {}
    assert controller.validate({**VALID, "website": "example.com"})[0]["website"] == "https://example.com"


def test_too_long_name_rejected():
    assert "name" in controller.validate({**VALID, "name": "x" * 101})[1]


def test_initials():
    assert controller.initials("Leapfrog Technology Nepal") == "LT"
    assert controller.initials("") == "?"


#TDD: access rules
def test_visitor_redirected_from_page(client):
    assert client.get("/employer/company-profile").location.endswith("/login")


def test_visitor_gets_401_on_api(client):
    assert client.put("/api/company-profile", json=VALID).status_code == 401


@pytest.mark.parametrize("role", ["job_seeker", "admin"])
def test_other_roles_get_403(client, role):
    login(client, role)
    assert client.get("/employer/company-profile").status_code == 403
    assert client.put("/api/company-profile", json=VALID).status_code == 403


def test_missing_csrf_rejected(client):
    login(client)
    csrf_for(client)
    assert put(client, VALID, token="wrong").status_code == 400


def test_invalid_data_returns_422_and_saves_nothing(client, db):
    login(client)
    response = put(client, {**VALID, "name": ""})
    assert response.status_code == 422 and "name" in response.get_json()["errors"]
    assert db == {}


# BDD scenarios
class TestFeatureCompanyProfile:
    """Feature: As an employer, I create and edit my company profile."""

    def test_scenario_employer_creates_profile(self, client, db):
        
        login(client)
      
        response = put(client, VALID)
        
        assert response.status_code == 200
        assert db[1]["name"] == "Leapfrog Technology"
        assert response.get_json()["initials"] == "LT"

    def test_scenario_employer_edits_profile_any_time(self, client, db):
        
        login(client)
        put(client, VALID)
        
        put(client, {**VALID, "location": "Pokhara"})
        
        assert db[1]["location"] == "Pokhara"
        assert "Pokhara" in client.get("/employer/company-profile").get_data(as_text=True)

    def test_scenario_each_employer_sees_only_their_own(self, client, db):
        
        login(client, user_id=1)
        put(client, VALID)
        login(client, user_id=2)
       
        page = client.get("/employer/company-profile").get_data(as_text=True)
        
        assert "Leapfrog" not in page

    def test_scenario_company_details_available_for_job_postings(self, client, db):
       
        login(client)
        put(client, VALID)
      
        company = controller.get_company_for_employer(1)
        
        assert company["industry"] == "Information Technology"
