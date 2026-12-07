"""Role-based access tests: TDD and BDD in a single file.

Run with:  python -m pytest -v
Needs only:  pip install pytest

To test your REAL app, change the `app` fixture (see the comment inside it)
and the URLs / menu text in the SETTINGS block.
"""
import pytest
from flask import Blueprint, Flask, render_template_string, session

from app.auth import ROLES, role_required

# ---------------------------------------------------------------- SETTINGS
PAGES = {"/dashboard": ROLES,
         "/employer/jobs": ("employer",),
         "/admin/users": ("admin",)}
API = {"/api/jobs": ("employer",),
       "/api/applications": ("job_seeker",),
       "/api/admin/users": ("admin",)}
MENUS = {"job_seeker": "Find jobs",
         "employer": "Post a job",
         "admin": "Manage users"}


# ---------------------------------------------------------------- FIXTURES
@pytest.fixture
def app():
    # Stand-in app. To use your real one, replace everything below with:
    #     from app import create_app
    #     flask_app = create_app()
    #     flask_app.config.update(TESTING=True, SECRET_KEY="test")
    #     return flask_app
    flask_app = Flask(__name__)
    flask_app.config.update(TESTING=True, SECRET_KEY="test")

    auth = Blueprint("auth", __name__)
    auth.add_url_rule("/login", "login", lambda: "login page")
    flask_app.register_blueprint(auth)

    @flask_app.route("/dashboard")
    @role_required(*ROLES)
    def dashboard():
        return render_template_string(
            "<nav>{% if r == 'job_seeker' %}Find jobs{% elif r == 'employer' %}"
            "Post a job{% else %}Manage users{% endif %}</nav><h1>{{ r }} dashboard</h1>",
            r=session["role"])

    for path, roles in PAGES.items():
        if path != "/dashboard":
            flask_app.add_url_rule(path, path, role_required(*roles)(lambda: "ok"))
    for path, roles in API.items():
        flask_app.add_url_rule(path, path, role_required(*roles)(lambda: ("ok", 200)),
                               methods=["GET", "POST"])
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login_as(client):
    def _login(role):
        with client.session_transaction() as s:
            s["user_id"] = 1
            s["role"] = role
    return _login


# ====================================================== PART 1: TDD (unit style)
def test_three_roles_are_defined():
    assert set(ROLES) == {"job_seeker", "employer", "admin"}


@pytest.mark.parametrize("path", PAGES)
def test_visitor_is_redirected_to_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert response.location.endswith("/login")


@pytest.mark.parametrize("path", API)
def test_visitor_gets_401_on_api(client, path):
    assert client.post(path).status_code == 401


@pytest.mark.parametrize("path", API)
@pytest.mark.parametrize("role", ROLES)
def test_api_is_403_outside_role(client, login_as, role, path):
    login_as(role)
    expected = 200 if role in API[path] else 403
    assert client.post(path).status_code == expected


@pytest.mark.parametrize("path", PAGES)
@pytest.mark.parametrize("role", ROLES)
def test_pages_follow_role(client, login_as, role, path):
    login_as(role)
    expected = 200 if role in PAGES[path] else 403
    assert client.get(path).status_code == expected


def test_unknown_role_is_rejected(client, login_as):
    login_as("hacker")
    assert client.get("/dashboard").status_code == 403


# ============================================ PART 2: BDD (Given / When / Then)
class TestFeatureRoleBasedAccess:
    """Feature: As a user, I see only the pages and actions allowed for my role."""

    @pytest.mark.parametrize("page", PAGES)
    def test_scenario_visitor_is_sent_to_login(self, client, page):
        # Given I am not logged in
        # When I open a protected page
        response = client.get(page)
        # Then I am redirected to the login page
        assert response.status_code == 302
        assert response.location.endswith("/login")

    @pytest.mark.parametrize("endpoint", API)
    @pytest.mark.parametrize("role", ROLES)
    def test_scenario_api_outside_role_is_rejected(self, client, login_as, role, endpoint):
        # Given I am logged in as <role>
        login_as(role)
        # When I send a request to <endpoint>
        response = client.post(endpoint)
        # Then I get 200 if my role is allowed, otherwise 403
        assert response.status_code == (200 if role in API[endpoint] else 403)

    @pytest.mark.parametrize("role", ROLES)
    def test_scenario_each_role_sees_its_own_menu(self, client, login_as, role):
        # Given I am logged in as <role>
        login_as(role)
        # When I open the dashboard
        page = client.get("/dashboard").get_data(as_text=True)
        # Then I see my own menu and dashboard
        assert MENUS[role] in page
        assert f"{role} dashboard" in page
        # And I do not see the other roles' menu items
        for other, text in MENUS.items():
            if other != role:
                assert text not in page