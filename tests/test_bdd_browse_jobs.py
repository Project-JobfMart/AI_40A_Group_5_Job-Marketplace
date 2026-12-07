"""BDD: runs the scenarios in features/browse_jobs.feature."""
import pytest
pytest_bdd = pytest.importorskip("pytest_bdd")
given = pytest_bdd.given
parsers = pytest_bdd.parsers
scenarios = pytest_bdd.scenarios
then = pytest_bdd.then
when = pytest_bdd.when
from conftest import login_as  # type: ignore[reportMissingImports]

scenarios("features/browse_jobs.feature")


@pytest.fixture()
def ctx():
    return {}


@given("I am not logged in")
def _guest(client):
    pass


@given(parsers.parse('I am logged in as "{role}"'))
def _logged_in(client, role):
    login_as(client, role)


@when("I open the jobs page")
def _open_jobs(client, ctx):
    ctx["html"] = client.get("/jobs").get_data(as_text=True)


@when(parsers.parse('I search for "{text}"'))
def _search(client, ctx, text):
    ctx["html"] = client.get("/jobs", query_string={"q": text}).get_data(as_text=True)


@when(parsers.parse('I filter by job type "{job_type}"'))
def _filter_type(client, ctx, job_type):
    ctx["html"] = client.get("/jobs", query_string={"job_type": job_type}).get_data(as_text=True)


@when(parsers.parse("I open the job number {job_id:d}"))
def _open_job(client, ctx, job_id):
    ctx["html"] = client.get(f"/jobs/{job_id}").get_data(as_text=True)


@then(parsers.parse('I see the job "{title}"'))
@then(parsers.parse('I see the message "{text}"'))
def _see(ctx, title=None, text=None):
    assert (title or text) in ctx["html"]


@then(parsers.parse('I do not see the job "{title}"'))
def _not_see(ctx, title):
    assert title not in ctx["html"]
