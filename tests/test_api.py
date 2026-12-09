"""TDD: JSON API + form flow for User Story #14, using the in-memory fake model (no database)."""
from conftest import api_post, login_as


# ---- access control -------------------------------------------------------------------
def test_anonymous_gets_401_json(client):
    with client.session_transaction() as s:      # a visitor already has a CSRF token from any earlier page view
        s["csrf_token"] = "tok"
    r = api_post(client, "/api/jobs/1/apply")
    assert r.status_code == 401 and r.get_json() == {"error": "Unauthorized"}
    assert client.get("/api/applications").status_code == 401


def test_employer_cannot_apply(client, fake):
    login_as(client, "employer")
    r = api_post(client, "/api/jobs/1/apply")
    assert r.status_code == 403 and fake.rows == []


def test_missing_csrf_is_rejected(client, fake):
    login_as(client)
    assert client.post("/api/jobs/1/apply", json={}).status_code == 403 and fake.rows == []


# ---- apply: success, confirmation, duplicates --------------------------------------------
def test_apply_creates_application_and_returns_confirmation(client, fake):
    login_as(client)
    r = api_post(client, "/api/jobs/1/apply", {"cover_note": "  Hire me  "})
    body = r.get_json()
    assert r.status_code == 201 and body["ok"] is True and body["code"] == "created"
    assert body["message"] == "Application submitted for Junior Python Developer at Himal Tech."
    assert body["application"]["status"] == "submitted" and body["application"]["status_label"] == "Submitted"
    assert fake.rows[0]["cover_note"] == "Hire me" and fake.rows[0]["candidate_id"] == 7


def test_apply_without_a_cover_note_is_fine(client, fake):
    login_as(client)
    assert api_post(client, "/api/jobs/1/apply").status_code == 201
    assert fake.rows[0]["cover_note"] is None


def test_duplicate_application_is_blocked(client, fake):
    login_as(client)
    assert api_post(client, "/api/jobs/1/apply").status_code == 201
    r = api_post(client, "/api/jobs/1/apply")
    assert r.status_code == 409 and r.get_json()["code"] == "already_applied"
    assert r.get_json()["application"]["status"] == "submitted"
    assert len(fake.rows) == 1


def test_two_different_candidates_can_apply_to_the_same_job(client, fake):
    login_as(client, user_id=7)
    api_post(client, "/api/jobs/1/apply")
    login_as(client, user_id=8)
    assert api_post(client, "/api/jobs/1/apply").status_code == 201 and len(fake.rows) == 2


def test_unknown_job_is_404(client, fake):
    login_as(client)
    r = api_post(client, "/api/jobs/999/apply")
    assert r.status_code == 404 and r.get_json()["code"] == "not_found" and fake.rows == []


def test_closed_job_is_rejected(client, fake):
    login_as(client)
    r = api_post(client, "/api/jobs/2/apply")
    assert r.status_code == 409 and r.get_json()["code"] == "job_closed" and fake.rows == []


def test_too_long_note_is_400(client, fake):
    login_as(client)
    r = api_post(client, "/api/jobs/1/apply", {"cover_note": "x" * 1001})
    assert r.status_code == 400 and r.get_json()["code"] == "invalid_note" and fake.rows == []


# ---- list + status ----------------------------------------------------------------------------
def test_list_shows_status_counts_and_newest_first(client, fake):
    login_as(client)
    for _ in range(1):
        api_post(client, "/api/jobs/1/apply")
    fake.jobs[3] = {"id": 3, "title": "Data Analyst Intern", "status": "open", "company_name": "Koshi Analytics"}
    api_post(client, "/api/jobs/3/apply")
    fake.rows[0]["status"] = "shortlisted"
    d = client.get("/api/applications").get_json()
    assert d["total"] == 2 and [i["title"] for i in d["items"]] == ["Data Analyst Intern", "Junior Python Developer"]
    assert d["counts"]["shortlisted"] == 1 and d["counts"]["submitted"] == 1
    assert d["items"][1]["status_label"] == "Shortlisted"


def test_list_filters_by_status_and_ignores_bad_filter(client, fake):
    login_as(client)
    api_post(client, "/api/jobs/1/apply")
    assert client.get("/api/applications?status=hired").get_json()["total"] == 0
    assert client.get("/api/applications?status=submitted").get_json()["total"] == 1
    assert client.get("/api/applications?status=%27%3B--").get_json()["total"] == 1  # invalid filter = all


def test_list_only_returns_my_applications(client, fake):
    login_as(client, user_id=7); api_post(client, "/api/jobs/1/apply")
    login_as(client, user_id=8)
    assert client.get("/api/applications").get_json()["total"] == 0


# ---- no-JavaScript form flow ------------------------------------------------------------------
def form_post(client, job_id, note=""):
    return client.post(f"/jobs/{job_id}/apply", data={"cover_note": note, "csrf_token": "tok"})


def test_form_success_redirects_to_my_applications_with_highlight(client, fake):
    login_as(client)
    r = form_post(client, 1, "Hello")
    assert r.status_code == 302 and r.headers["Location"].endswith("/applications?new=1")
    with client.session_transaction() as s:
        assert ("success", "Application submitted for Junior Python Developer at Himal Tech.") in s["_flashes"]


def test_form_duplicate_redirects_back_with_info_message(client, fake):
    login_as(client)
    form_post(client, 1)
    r = form_post(client, 1)
    assert r.status_code == 302 and r.headers["Location"].endswith("/jobs/1")
    with client.session_transaction() as s:
        assert ("info", "You've already applied to this job.") in s["_flashes"]
    assert len(fake.rows) == 1


def test_form_requires_csrf(client, fake):
    login_as(client)
    assert client.post("/jobs/1/apply", data={}).status_code == 403 and fake.rows == []
