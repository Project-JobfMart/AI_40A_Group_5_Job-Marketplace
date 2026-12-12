from pytest_bdd import given, parsers, scenarios, then, when
from conftest import login, upload

scenarios("features")


@given("I am a logged in job seeker")
def seeker(client):
    login(client)


@when(parsers.parse('I upload "{name}"'))
def do_upload(client, name):
    assert upload(client, name).status_code == 201


@then(parsers.parse('my profile shows "{name}"'))
def shows(client, name):
    assert client.get("/api/cv").json["name"] == name


@when(parsers.parse('I search for "{q}"'), target_fixture="results")
def do_search(client, q):
    return client.get("/api/jobs", query_string={"q": q}).json


@then(parsers.parse("I see {n:d} job"))
def count(results, n):
    assert len(results) == n
