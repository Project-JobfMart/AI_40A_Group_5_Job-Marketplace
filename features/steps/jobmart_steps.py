"""Behave step definitions exercising every single user story (Stories 1 to 30)."""

import io
import re
from behave import given, then, when
from werkzeug.security import generate_password_hash


def _csrf_for(context, path="/login"):
    res = context.client.get(path)
    match = re.search(r'name="_csrf_token"\s+value="([^"]+)"', res.get_data(as_text=True))
    if not match:
        match = re.search(r'name="csrf-token"\s+content="([^"]+)"', res.get_data(as_text=True))
    assert match, f"Missing CSRF token at {path}"
    return match.group(1)


@given('a verified "{role}" user "{email}" with password "{password}"')
def step_seed_user(context, role, email, password):
    context.db.execute(
        "INSERT INTO users (name, email, password_hash, role, verified, active) VALUES (%s, %s, %s, %s, 1, 1)",
        (email.split("@")[0].title(), email.lower(), generate_password_hash(password), role),
    )


@given('an open job "{title}" by "{company}" in "{location}" requiring "{skills}"')
def step_seed_job(context, title, company, location, skills):
    emp_email = f"{company.lower().replace(' ', '')}@co.np"
    existing = next((u for u in context.db.users if u["email"] == emp_email), None)
    if existing:
        emp_id = existing["id"]
    else:
        emp_id = context.db.execute(
            "INSERT INTO users (name, email, password_hash, role, verified, active) VALUES (%s, %s, %s, 'employer', 1, 1)",
            (f"{company} Owner", emp_email, generate_password_hash("Password123!")),
        )
    comp = next((c for c in context.db.companies if c["owner_id"] == emp_id), None)
    if comp:
        comp_id = comp["id"]
    else:
        comp_id = context.db.execute(
            "INSERT INTO companies (owner_id, name, description, location, website) VALUES (%s, %s, %s, %s, %s)",
            (emp_id, company, "Engineering team in Nepal building software.", location, "https://example.np"),
        )
    job_id = context.db.execute(
        "INSERT INTO jobs (company_id, title, description, location, type, salary, salary_min_npr, min_experience, education, remote_ok) "
        "VALUES (%s, %s, %s, %s, 'Full-time', 'NPR 45,000', 45000, 1, 'Bachelors', 0)",
        (comp_id, title, "Full-stack and AI engineering responsibilities in Nepal.", location),
    )
    for sk in [s.strip() for s in skills.split(",") if s.strip()]:
        existing_sk = next((s for s in context.db.skills if s["name"].lower() == sk.lower()), None)
        sid = existing_sk["id"] if existing_sk else context.db.execute(
            "INSERT INTO skills (name, category, taxonomy_code) VALUES (%s, 'Technical', '')", (sk,)
        )
        context.db.execute("INSERT INTO job_skills (job_id, skill_id, required) VALUES (%s, %s, 1)", (job_id, sid))


@when('I register as "{name}" with email "{email}", password "{password}", and role "{role}"')
def step_register(context, name, email, password, role):
    csrf = _csrf_for(context, "/register")
    context.last_response = context.client.post(
        "/register",
        data={"_csrf_token": csrf, "name": name, "email": email, "password": password, "role": role},
        follow_redirects=True,
    )
    body = context.last_response.get_data(as_text=True)
    m = re.search(r'/verify/([A-Za-z0-9_\-]+)', body)
    if m:
        context.tokens["verify"] = m.group(1)


@when("I visit my verification link")
def step_verify_link(context):
    tok = context.tokens["verify"]
    context.last_response = context.client.get(f"/verify/{tok}", follow_redirects=True)


@when('I log in with email "{email}" and password "{password}"')
def step_login(context, email, password):
    session = context.client.get("/api/auth/session").get_json()
    if session.get("user"):
        context.client.post(
            "/api/auth/logout",
            json={},
            headers={"X-CSRF-Token": session["csrf_token"]},
        )
    csrf = _csrf_for(context, "/login")
    context.last_response = context.client.post(
        "/login",
        data={"_csrf_token": csrf, "email": email, "password": password},
        follow_redirects=True,
    )


@when('I request a password reset for "{email}"')
def step_forgot_pw(context, email):
    csrf = _csrf_for(context, "/forgot-password")
    context.last_response = context.client.post(
        "/forgot-password",
        data={"_csrf_token": csrf, "email": email},
        follow_redirects=True,
    )
    body = context.last_response.get_data(as_text=True)
    m = re.search(r'/reset-password/([A-Za-z0-9_\-]+)', body)
    if m:
        context.tokens["reset"] = m.group(1)


@when('I reset my password using the reset token to "{new_pw}"')
def step_reset_pw(context, new_pw):
    tok = context.tokens["reset"]
    csrf = _csrf_for(context, f"/reset-password/{tok}")
    context.last_response = context.client.post(
        f"/reset-password/{tok}",
        data={"_csrf_token": csrf, "password": new_pw},
        follow_redirects=True,
    )


@when('I change my password from "{old_pw}" to "{new_pw}"')
def step_change_pw(context, old_pw, new_pw):
    csrf = _csrf_for(context, "/change-password")
    context.last_response = context.client.post(
        "/change-password",
        data={"_csrf_token": csrf, "old_password": old_pw, "new_password": new_pw},
        follow_redirects=True,
    )


@when('I visit "{path}"')
@when('browsing "{path}"')
def step_visit(context, path):
    context.last_response = context.client.get(path)


@when('I save my seeker profile in "{location}" with {years:d} year experience and "{education}"')
def step_save_seeker_profile(context, location, years, education):
    csrf = _csrf_for(context, "/seeker/profile")
    context.last_response = context.client.post(
        "/seeker/profile",
        data={
            "_csrf_token": csrf,
            "headline": "CS Student",
            "location": location,
            "experience_years": str(years),
            "education": education,
            "min_salary_npr": "35000",
            "job_types": ["Full-time"],
        },
        follow_redirects=True,
    )


@when('I add skill "{skill}" at level "{level}"')
def step_add_skill(context, skill, level):
    csrf = _csrf_for(context, "/seeker/profile")
    context.last_response = context.client.post(
        "/seeker/skills",
        data={"_csrf_token": csrf, "skill_name": skill, "level": level},
        follow_redirects=True,
    )


@when('I remove skill "{skill}"')
def step_remove_skill(context, skill):
    sid = next(s["id"] for s in context.db.skills if s["name"].lower() == skill.lower())
    csrf = _csrf_for(context, "/seeker/profile")
    context.last_response = context.client.post(
        f"/seeker/skills/{sid}/delete",
        data={"_csrf_token": csrf},
        follow_redirects=True,
    )


@when('I save company "{name}" in "{location}"')
def step_save_company(context, name, location):
    csrf = _csrf_for(context, "/employer/company")
    context.last_response = context.client.post(
        "/employer/company",
        data={
            "_csrf_token": csrf,
            "name": name,
            "location": location,
            "description": "Engineering company in Nepal building reliable software.",
            "website": "https://company.np",
        },
        follow_redirects=True,
    )


@when('I publish job "{title}" in "{location}" requiring "{skills}"')
def step_publish_job(context, title, location, skills):
    csrf = _csrf_for(context, "/employer/jobs/new")
    context.last_response = context.client.post(
        "/employer/jobs/new",
        data={
            "_csrf_token": csrf,
            "title": title,
            "location": location,
            "type": "Full-time",
            "min_experience": "1",
            "education": "Bachelors",
            "salary": "NPR 45,000",
            "salary_min_npr": "45000",
            "required_skills": skills,
            "description": "Build and test Python Flask applications for Jobmart Nepal.",
        },
        follow_redirects=True,
    )


@when('I edit the first job title to "{new_title}"')
def step_edit_first_job(context, new_title):
    jid = context.db.jobs[0]["id"]
    csrf = _csrf_for(context, f"/employer/jobs/{jid}/edit")
    context.last_response = context.client.post(
        f"/employer/jobs/{jid}/edit",
        data={
            "_csrf_token": csrf,
            "title": new_title,
            "location": context.db.jobs[0]["location"],
            "type": "Full-time",
            "min_experience": "1",
            "education": "Bachelors",
            "salary": "NPR 55,000",
            "salary_min_npr": "55000",
            "required_skills": "Python, MySQL",
            "description": "Updated engineering job description in Nepal.",
        },
        follow_redirects=True,
    )


@when("I close the first job")
def step_close_first_job(context):
    jid = context.db.jobs[0]["id"]
    csrf = _csrf_for(context, "/employer/dashboard")
    context.last_response = context.client.post(
        f"/employer/jobs/{jid}/status",
        data={"_csrf_token": csrf, "status": "closed"},
        follow_redirects=True,
    )


@when("I delete the first job")
def step_delete_first_job(context):
    jid = context.db.jobs[0]["id"]
    csrf = _csrf_for(context, "/employer/dashboard")
    context.last_response = context.client.post(
        f"/employer/jobs/{jid}/delete",
        data={"_csrf_token": csrf},
        follow_redirects=True,
    )


@when("I open the first job detail page")
def step_open_first_job(context):
    jid = context.db.jobs[0]["id"]
    context.last_response = context.client.get(f"/jobs/{jid}")


@when('I upload an invalid CV file "{filename}"')
def step_upload_bad_cv(context, filename):
    csrf = _csrf_for(context, "/seeker/profile")
    context.last_response = context.client.post(
        "/seeker/cv",
        data={"_csrf_token": csrf, "cv_file": (io.BytesIO(b"MZbad"), filename)},
        content_type="multipart/form-data",
        follow_redirects=True,
    )


@when('I upload a valid PDF CV "{filename}"')
def step_upload_cv(context, filename):
    csrf = _csrf_for(context, "/seeker/profile")
    context.last_response = context.client.post(
        "/seeker/cv",
        data={"_csrf_token": csrf, "cv_file": (io.BytesIO(b"%PDF-1.4 demo"), filename)},
        content_type="multipart/form-data",
        follow_redirects=True,
    )


@when('I try to download the CV of "{email}"')
def step_download_cv_of(context, email):
    uid = next(u["id"] for u in context.db.users if u["email"] == email.lower())
    context.last_response = context.client.get(f"/cv/{uid}")




@when('I apply to the first job with cover note "{note}"')
def step_apply_first(context, note):
    jid = context.db.jobs[0]["id"]
    csrf = _csrf_for(context, f"/jobs/{jid}")
    context.last_response = context.client.post(
        f"/jobs/{jid}/apply",
        data={"_csrf_token": csrf, "cover_note": note},
        follow_redirects=True,
    )


@when("I view applicants for the first job")
def step_view_applicants(context):
    jid = context.db.jobs[0]["id"]
    context.last_response = context.client.get(f"/employer/jobs/{jid}/applicants")


@when('I update the first application status to "{status}"')
def step_update_app_status(context, status):
    aid = context.db.applications[0]["id"]
    jid = context.db.applications[0]["job_id"]
    csrf = _csrf_for(context, f"/employer/jobs/{jid}/applicants")
    context.last_response = context.client.post(
        f"/employer/applications/{aid}/status",
        data={"_csrf_token": csrf, "status": status},
        follow_redirects=True,
    )
















@then('user "{email}" should have a non-plain password hash in the database')
def step_assert_hashed_pw(context, email):
    user = next(u for u in context.db.users if u["email"] == email.lower())
    assert user["password_hash"] != "Password123!"
    assert ":" in user["password_hash"]


@then('the JSON session API should show authenticated email "{email}"')
def step_assert_session_email(context, email):
    res = context.client.get("/api/auth/session")
    assert res.status_code == 200
    data = res.get_json()
    assert data["user"] is not None
    assert data["user"]["email"] == email.lower()






@then('the response should contain "{text}"')
@then('browsing "{path}" should contain "{text}"')
def step_assert_contains(context, text, path=None):
    if path:
        context.last_response = context.client.get(path)
    body = context.last_response.get_data(as_text=True)
    assert text.lower() in body.lower(), f"Expected '{text}' in response body."


@then('browsing "{path}" should not contain "{text}"')
def step_assert_not_contains(context, path, text):
    context.last_response = context.client.get(path)
    body = context.last_response.get_data(as_text=True)
    assert text.lower() not in body.lower(), f"Did not expect '{text}' in response body."


@then("the response status should be {status:d}")
def step_assert_status(context, status):
    assert context.last_response.status_code == status

@when('I import ESCO taxonomy CSV mapping "{src}" to "{tgt}" with weight "{weight}"')
def step_import_taxonomy(context, src, tgt, weight):
    csrf = context.client.get("/api/auth/session").get_json()["csrf_token"]
    csv_text = f"source_skill,target_skill,relation_type,similarity_weight,source_standard\n{src},{tgt},same_family,{weight},ESCO"
    context.last_response = context.client.post(
        "/admin/evaluation/taxonomy",
        data={"_csrf_token": csrf, "taxonomy_text": csv_text},
        follow_redirects=True,
    )

@when("I mark all notifications read via API")
def step_mark_all_notif(context):
    csrf = _csrf_for(context, "/seeker/notifications")
    context.last_response = context.client.post(
        "/api/notifications/read-all",
        headers={"X-CSRF-Token": csrf},
        json={},
    )


@when('I request the match API for the first job in "{mode}" mode')
def step_request_match(context, mode):
    job_id = context.db.jobs[0]["id"]
    context.last_response = context.client.get(f"/api/match/{job_id}?mode={mode}")


@when("I toggle save on the first job")
def step_toggle_save_first_job(context):
    job_id = context.db.jobs[0]["id"]
    csrf = _csrf_for(context, "/jobs")
    context.last_response = context.client.post(
        f"/api/jobs/{job_id}/save",
        json={},
        headers={"X-CSRF-Token": csrf},
    )


@then("the JSON saved jobs count should be 0")
def step_assert_no_saved_jobs(context):
    response = context.client.get("/api/seeker/saved")
    assert response.status_code == 200
    assert response.get_json()["jobs"] == []


@then("the JSON match response should return a total between 0 and 100")
def step_assert_match_total(context):
    assert context.last_response.status_code == 200
    total = context.last_response.get_json()["total"]
    assert 0 <= total <= 100


@then("the JSON match response should have 5 weighted dimensions totaling total")
def step_assert_match_dimensions(context):
    assert context.last_response.status_code == 200
    result = context.last_response.get_json()
    dimensions = ("skills", "experience", "education", "location", "preferences")
    assert all(dimension in result for dimension in dimensions)
    assert sum(result[dimension] for dimension in dimensions) == result["total"]


@then('the JSON match explanation should list "{matched}" as matched and "{missing}" as missing')
def step_assert_match_explanation(context, matched, missing):
    assert context.last_response.status_code == 200
    explanation = context.last_response.get_json()["explanation"]
    assert any(item["skill"] == matched for item in explanation["matched_skills"])
    assert any(item["skill"] == missing for item in explanation["missing_skills"])


@then('the JSON match explanation should list "{skill}" as a partial match')
def step_assert_partial_match(context, skill):
    assert context.last_response.status_code == 200
    explanation = context.last_response.get_json()["explanation"]
    assert any(item["required_skill"] == skill for item in explanation["partial_skills"])


@then("the JSON unread notification count should be 0")
def step_assert_unread_notification_count(context):
    assert context.last_response.status_code == 200
    assert context.last_response.get_json()["unread_count"] == 0


@then('the job search filters should retain location "{location}" and sort "{sort}"')
def step_assert_job_search_filters(context, location, sort):
    assert context.last_response.status_code == 200
    body = context.last_response.get_data(as_text=True)
    assert f'value="{location}" selected' in body
    assert f'value="{sort}" selected' in body

@when('I moderate the first job to "{status}" with reason "{reason}"')
def step_moderate_first(context, status, reason):
    jid = context.db.jobs[0]["id"]
    csrf = _csrf_for(context, "/admin/moderation")
    context.last_response = context.client.post(
        f"/admin/jobs/{jid}/moderate",
        data={"_csrf_token": csrf, "status": status, "reason": reason},
        follow_redirects=True,
    )
@when('I toggle user "{email}" active state to false')
def step_deactivate_user(context, email):
    uid = next(u["id"] for u in context.db.users if u["email"] == email.lower())
    csrf = _csrf_for(context, "/admin/users")
    context.last_response = context.client.post(
        f"/admin/users/{uid}/toggle",
        data={"_csrf_token": csrf, "active": "0"},
        follow_redirects=True,
    )

@when('I import team evaluation pairs CSV for the first job and "{email}"')
def step_import_pairs(context, email):
    jid = context.db.jobs[0]["id"]
    uid = next(u["id"] for u in context.db.users if u["email"] == email.lower())
    csrf = _csrf_for(context, "/admin/evaluation")
    context.last_response = context.client.post(
        "/admin/evaluation/pairs",
        data={
            "_csrf_token": csrf,
            "pairs_text": f"job_id,candidate_user_id,relevance_label,notes,labeled_by\n{jid},{uid},2,Fit,Group5",
        },
        follow_redirects=True,
    )