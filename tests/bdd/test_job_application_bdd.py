"""BDD for User Story #14 (pytest-bdd, real database). Run: RUN_DB_TESTS=1 MYSQL_DB=jobmart_test pytest tests/applications/bdd"""
import html
import os
import re
import sys
import uuid

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from werkzeug.security import generate_password_hash

pytestmark = pytest.mark.skipif(os.environ.get("RUN_DB_TESTS") != "1", reason="needs MySQL (RUN_DB_TESTS=1)")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

scenarios("features/job_application.feature")
PASSWORD = "Str0ng!pass1"


@pytest.fixture(scope="module")
def app():
    import config
    if not config.MYSQL_DB.endswith("_test"):
        pytest.skip("Refusing to run on a database whose name does not end with _test")
    from app import create_app
    a = create_app(init_db=True)
    a.config["TESTING"] = True
    return a


@pytest.fixture()
def db(app):
    from app.database import Database
    return Database()


class Browser:
    def __init__(self, app):
        self.c = app.test_client()
        self.c.get("/login")                      # starts a session with a CSRF token
        self.last = None

    def token(self):
        with self.c.session_transaction() as s:
            return s["csrf_token"]

    def post(self, url, data=None, follow=True):
        self.last = self.c.post(url, data={**(data or {}), "csrf_token": self.token()}, follow_redirects=follow)
        return self.last

    def get(self, url):
        self.last = self.c.get(url, follow_redirects=True)
        return self.last

    @property
    def text(self):
        return html.unescape(self.last.get_data(as_text=True))   # Jinja escapes ' as &#39;


@pytest.fixture()
def ctx():
    return {"jobs": {}, "candidate_id": None}


def make_user(db, role, company=None):
    tag = uuid.uuid4().hex[:8]
    email = f"{role[:1]}{tag}@x.np"
    uid = db.execute("INSERT INTO users (name,email,password,role,email_verified) VALUES (%s,%s,%s,%s,1)",
                     (f"Test {role}", email, generate_password_hash(PASSWORD), role))[0]
    if company:
        db.execute("INSERT INTO company_profiles (user_id, company_name) VALUES (%s,%s)", (uid, company))
    return uid, email


def make_job(db, ctx, title, company, status):
    emp, _ = make_user(db, "employer", company)
    ctx["jobs"][title] = db.execute(
        "INSERT INTO jobs (employer_id,title,description,location,job_type,status) VALUES (%s,%s,'Great role','Kathmandu','Full-time',%s)",
        (emp, f"{title}", status))[0]


def login(app, db, role, ctx):
    b = Browser(app)
    uid, email = make_user(db, role)
    r = b.post("/login", {"email": email, "password": PASSWORD}, follow=False)
    assert r.status_code == 302 and "/login" not in r.headers["Location"]
    if role == "candidate":
        ctx["candidate_id"] = uid
    return b


# ---- Given -------------------------------------------------------------------------------------
@given(parsers.parse('an open job "{title}" at "{company}"'))
def _open_job(db, ctx, title, company):
    make_job(db, ctx, title, company, "open")


@given(parsers.parse('a closed job "{title}" at "{company}"'))
def _closed_job(db, ctx, title, company):
    make_job(db, ctx, title, company, "closed")


@given("I am logged in as a job seeker", target_fixture="browser")
def _seeker(app, db, ctx):
    return login(app, db, "candidate", ctx)


@given("I am logged in as an employer", target_fixture="browser")
def _employer(app, db, ctx):
    return login(app, db, "employer", ctx)


@given("I am not logged in", target_fixture="browser")
def _visitor(app):
    return Browser(app)


@given(parsers.parse('I have applied to "{title}"'))
def _already_applied(browser, ctx, title):
    browser.post(f"/jobs/{ctx['jobs'][title]}/apply", {"cover_note": ""})


# ---- When --------------------------------------------------------------------------------------
@when(parsers.parse('I open the job detail page for "{title}"'))
def _open_detail(browser, ctx, title):
    browser.get(f"/jobs/{ctx['jobs'][title]}")


@when(parsers.re(r'I apply to "(?P<title>[^"]+)" with the note "(?P<note>[^"]*)"'))
def _apply(browser, ctx, title, note):
    browser.post(f"/jobs/{ctx['jobs'][title]}/apply", {"cover_note": note})


@when(parsers.parse('the employer changes my application status to "{status}"'))
def _employer_changes_status(db, ctx, status):
    db.execute("UPDATE applications SET status=%s WHERE candidate_id=%s", (status, ctx["candidate_id"]))


@when("I open My Applications")
def _open_my_apps(browser):
    browser.get("/applications")


@when(parsers.parse('I open My Applications filtered by "{status}"'))
def _open_filtered(browser, status):
    browser.get(f"/applications?status={status}")


# ---- Then --------------------------------------------------------------------------------------
@then("I see an Apply button")
def _sees_apply(browser):
    assert "data-aw-open" in browser.text and re.search(r"data-aw-open\s*>", browser.text)


@then("I do not see an Apply button")
def _no_apply(browser):
    assert re.search(r"data-aw-open\s+hidden", browser.text)


@then(parsers.parse('I see the text "{text}"'))
def _sees_text(browser, text):
    assert text in browser.text


@then(parsers.parse('I do not see "{text}"'))
def _not_sees_text(browser, text):
    assert text not in browser.text


@then("I am taken to My Applications")
def _on_my_apps(browser):
    assert browser.last.request.path == "/applications"


@then(parsers.parse('"{title}" is listed with the status "{label}"'))
def _listed_with_status(browser, title, label):
    card = re.search(r'<article class="app-card[^"]*".*?</article>', browser.text, re.S)
    assert card and title in card.group(0) and f"</span> {label}</span>" in card.group(0)


@then(parsers.parse("I have exactly {n:d} application"))
@then(parsers.parse("I have exactly {n:d} applications"))
def _count(db, ctx, n):
    assert db.fetch_one("SELECT COUNT(*) c FROM applications WHERE candidate_id=%s", (ctx["candidate_id"],))["c"] == n


@then("I am sent to the login page")
def _login_page(browser):
    assert browser.last.request.path == "/login"
