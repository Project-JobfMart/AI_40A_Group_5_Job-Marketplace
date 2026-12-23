from pytest_bdd import given, parsers, scenarios, then, when

from app.models.user_model import User

from tests.test_user_stories_2_11 import post_form, set_session


scenarios("features/stories_02_11.feature")


@given("a registered account that has not verified its email")
def unverified_account(client, monkeypatch):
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


@when("the account owner signs in")
def sign_in(client):
    return post_form(
        client,
        "/login",
        {
            "email": "candidate@example.com",
            "role": "candidate",
            "password": "StrongPass9",
        },
    )


@then("the sign-in page asks them to verify their email")
def sees_verification_prompt(sign_in):
    assert b"Please verify your email before signing in." in sign_in.data


@given("an employer has an open job posting")
def employer_has_job(client):
    set_session(client, user_id=7, role="employer")


@when("the employer closes that posting")
def close_posting(client):
    return post_form(client, "/employer/jobs/status/1", {"status": "closed"})


@then("the posting is shown as closed")
def posting_is_closed(client, close_posting):
    assert close_posting.status_code == 302
    assert client.jobs.rows[1]["status"] == "closed"
