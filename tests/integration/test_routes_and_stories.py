"""Per-story integration & JSON API TDD tests covering all 30 Jobmart Nepal stories (pytest)."""

import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from tests.conftest import FakeDatabase


@pytest.fixture()
def ctx(tmp_path):
    db = FakeDatabase()
    app = create_app(
        test_config={
            "TESTING": True,
            "WTF_CSRF_ENABLED": True,
            "SECRET_KEY": "pytest-story-secret",
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "DEBUG": True,
        },
        db_override=db,
    )
    return app, db


def _csrf(client, path="/login") -> str:
    res = client.get(path)
    m = re.search(r'name="_csrf_token"\s+value="([^"]+)"', res.get_data(as_text=True))
    assert m, f"Missing CSRF token at {path}"
    return m.group(1)


def _seed_user(db, role="seeker", email="u@nepal.org", pw="Password123!", name="User", verified=1, active=1):
    return db.execute(
        "INSERT INTO users (name, email, password_hash, role, verified, active) VALUES (%s, %s, %s, %s, %s, %s)",
        (name, email, generate_password_hash(pw), role, verified, active),
    )


def _api_login(client, email, password):
    tok = _csrf(client, "/login")
    res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
        headers={"X-CSRF-Token": tok},
    )
    return res, res.get_json()


def _seed_employer_job(db, title="Junior Python Dev", loc="Kathmandu", jtype="Full-time", min_exp=1, skills=("Python", "Flask"), owner_email="emp@co.np"):
    emp_id = _seed_user(db, role="employer", email=owner_email, name="Emp Owner")
    comp_id = db.execute(
        "INSERT INTO companies (owner_id, name, description, location, website) VALUES (%s, %s, %s, %s, %s)",
        (emp_id, f"Co-{emp_id}", "Software engineering company in Nepal.", loc, "https://co.np"),
    )
    jid = db.execute(
        "INSERT INTO jobs (company_id, title, description, location, type, salary, salary_min_npr, min_experience, education, remote_ok) "
        "VALUES (%s, %s, %s, %s, %s, 'NPR 50,000', 50000, %s, 'Bachelors', 0)",
        (comp_id, title, "Build web and AI systems with Python and MySQL.", loc, jtype, min_exp),
    )
    for sk in skills:
        sid = db.execute("INSERT INTO skills (name, category, taxonomy_code) VALUES (%s, 'Technical', '')", (sk,))
        db.execute("INSERT INTO job_skills (job_id, skill_id, required) VALUES (%s, %s, 1)", (jid, sid))
    return emp_id, comp_id, jid


def test_story_01_registration_and_duplicate_rejected(ctx):
    app, db = ctx
    c = app.test_client()
    csrf = _csrf(c, "/register")
    r1 = c.post(
        "/api/auth/register",
        json={"name": "Aakash", "email": "aakash@np.org", "password": "Password123!", "role": "seeker"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r1.status_code == 201
    assert db.users[-1]["password_hash"] != "Password123!"
    r2 = c.post(
        "/api/auth/register",
        json={"name": "Aakash2", "email": "aakash@np.org", "password": "Password123!", "role": "seeker"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r2.status_code == 400
    assert "already exists" in r2.get_json()["error"].lower()


def test_story_02_email_verification_single_use(ctx):
    app, _ = ctx
    c = app.test_client()
    csrf = _csrf(c, "/register")
    reg = c.post(
        "/api/auth/register",
        json={"name": "Rachana", "email": "rachana@np.org", "password": "Password123!", "role": "seeker"},
        headers={"X-CSRF-Token": csrf},
    ).get_json()
    tok = reg["verify_token"]
    assert c.get(f"/api/auth/verify/{tok}").status_code == 200
    assert c.get(f"/api/auth/verify/{tok}").status_code == 400


def test_story_03_login_uniform_errors(ctx):
    app, db = ctx
    _seed_user(db, email="ribisha@np.org", pw="Password123!")
    c = app.test_client()
    r_bad_email, j1 = _api_login(c, "nobody@np.org", "Password123!")
    r_bad_pw, j2 = _api_login(c, "ribisha@np.org", "WrongPass!")
    assert r_bad_email.status_code == 401 and r_bad_pw.status_code == 401
    assert j1["error"] == j2["error"] == "Invalid email or password."
    r_ok, j3 = _api_login(c, "ribisha@np.org", "Password123!")
    assert r_ok.status_code == 200 and j3["user"]["email"] == "ribisha@np.org"


def test_story_04_password_reset_token(ctx):
    app, db = ctx
    _seed_user(db, email="safal@np.org", pw="OldPass123!")
    c = app.test_client()
    csrf = _csrf(c, "/forgot-password")
    forgot = c.post("/api/auth/forgot-password", json={"email": "safal@np.org"}, headers={"X-CSRF-Token": csrf}).get_json()
    rtok = forgot["reset_token"]
    r_reset = c.post(f"/api/auth/reset-password/{rtok}", json={"password": "NewPass123!"}, headers={"X-CSRF-Token": csrf})
    assert r_reset.status_code == 200
    login_response, login_body = _api_login(c, "safal@np.org", "NewPass123!")
    assert login_response.status_code == 200
    assert c.post(
        f"/api/auth/reset-password/{rtok}",
        json={"password": "Reuse123!"},
        headers={"X-CSRF-Token": login_body["csrf_token"]},
    ).status_code == 400


def test_story_05_role_based_access(ctx):
    app, db = ctx
    _seed_user(db, role="seeker", email="seek@np.org")
    c = app.test_client()
    _api_login(c, "seek@np.org", "Password123!")
    assert c.get("/employer/dashboard").status_code == 403


def test_story_06_change_password_checks_old_password(ctx):
    app, db = ctx
    _seed_user(db, role="seeker", email="cpw@np.org", pw="Initial123!")
    c = app.test_client()
    _, body = _api_login(c, "cpw@np.org", "Initial123!")
    tok = body["csrf_token"]
    bad = c.post("/api/auth/change-password", json={"old_password": "Wrong", "new_password": "Updated123!"}, headers={"X-CSRF-Token": tok})
    assert bad.status_code == 400
    ok = c.post("/api/auth/change-password", json={"old_password": "Initial123!", "new_password": "Updated123!"}, headers={"X-CSRF-Token": tok})
    assert ok.status_code == 200


def test_story_07_candidate_profile_create_and_edit(ctx):
    app, db = ctx
    _seed_user(db, role="seeker", email="prof@np.org")
    c = app.test_client()
    _, body = _api_login(c, "prof@np.org", "Password123!")
    res = c.post(
        "/api/seeker/profile",
        json={"headline": "AI Student", "education": "Bachelors", "experience_years": 2, "location": "Pokhara", "min_salary_npr": 45000},
        headers={"X-CSRF-Token": body["csrf_token"]},
    )
    assert res.status_code == 200
    assert res.get_json()["profile"]["location"] == "Pokhara"


def test_story_08_skills_management_without_duplicates(ctx):
    app, db = ctx
    _seed_user(db, role="seeker", email="sk@np.org")
    c = app.test_client()
    _, body = _api_login(c, "sk@np.org", "Password123!")
    tok = body["csrf_token"]
    r1 = c.post("/api/seeker/skills", json={"skill_name": "Python", "level": "Advanced"}, headers={"X-CSRF-Token": tok})
    assert r1.status_code == 200
    r_dup = c.post("/api/seeker/skills", json={"skill_name": "python", "level": "Beginner"}, headers={"X-CSRF-Token": tok})
    assert r_dup.status_code == 400
    sid = r1.get_json()["skills"][0]["id"]
    r_del = c.delete(f"/api/seeker/skills/{sid}", headers={"X-CSRF-Token": tok})
    assert r_del.status_code == 200 and r_del.get_json()["skills"] == []


def test_story_09_company_profile_create_and_edit(ctx):
    app, db = ctx
    _seed_user(db, role="employer", email="co@np.org")
    c = app.test_client()
    _, body = _api_login(c, "co@np.org", "Password123!")
    res = c.post(
        "/api/employer/company",
        json={"name": "Kathmandu AI", "description": "Building ethical AI tools in Nepal.", "location": "Kathmandu", "website": "kai.np"},
        headers={"X-CSRF-Token": body["csrf_token"]},
    )
    assert res.status_code == 200
    assert res.get_json()["company"]["name"] == "Kathmandu AI"


def test_story_10_post_job_with_required_skills(ctx):
    app, db = ctx
    _seed_user(db, role="employer", email="post@np.org")
    c = app.test_client()
    _, body = _api_login(c, "post@np.org", "Password123!")
    tok = body["csrf_token"]
    c.post("/api/employer/company", json={"name": "TechCo", "description": "Software team in Nepal.", "location": "Kathmandu"}, headers={"X-CSRF-Token": tok})
    res = c.post(
        "/api/employer/jobs",
        json={"title": "Backend Intern", "description": "Build Flask APIs and SQL queries.", "location": "Kathmandu", "type": "Internship", "required_skills": "Python, MySQL"},
        headers={"X-CSRF-Token": tok},
    )
    assert res.status_code == 201
    assert len(res.get_json()["job"]["skills"]) == 2


def test_story_11_owner_edits_closes_and_deletes_own_jobs(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, owner_email="own1@np.org")
    _seed_user(db, role="employer", email="other@np.org")
    c_owner = app.test_client()
    c_other = app.test_client()
    _, b1 = _api_login(c_owner, "own1@np.org", "Password123!")
    _, b2 = _api_login(c_other, "other@np.org", "Password123!")

    assert c_other.patch(f"/api/employer/jobs/{jid}/status", json={"status": "closed"}, headers={"X-CSRF-Token": b2["csrf_token"]}).status_code == 403
    assert c_owner.patch(f"/api/employer/jobs/{jid}/status", json={"status": "closed"}, headers={"X-CSRF-Token": b1["csrf_token"]}).status_code == 200
    assert db.jobs[0]["status"] == "closed"
    assert c_owner.delete(f"/api/employer/jobs/{jid}", headers={"X-CSRF-Token": b1["csrf_token"]}).status_code == 200
    assert db.jobs == []


def test_story_12_browse_open_jobs_and_detail_page(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, title="Open AI Engineer")
    c = app.test_client()
    res = c.get("/api/jobs")
    assert res.status_code == 200 and res.get_json()["total"] == 1
    assert c.get(f"/jobs/{jid}").status_code == 200
    assert c.get(f"/api/jobs/{jid}").get_json()["job"]["title"] == "Open AI Engineer"


def test_story_13_cv_upload_validation_and_privacy(ctx):
    app, db = ctx
    uid = _seed_user(db, role="seeker", email="cv@np.org")
    _seed_user(db, role="seeker", email="snoop@np.org")
    c = app.test_client()
    c_snoop = app.test_client()
    _, b = _api_login(c, "cv@np.org", "Password123!")
    _api_login(c_snoop, "snoop@np.org", "Password123!")

    bad = c.post("/api/seeker/cv", data={"cv_file": (io.BytesIO(b"x"), "bad.exe")}, headers={"X-CSRF-Token": b["csrf_token"]}, content_type="multipart/form-data")
    assert bad.status_code == 400
    ok = c.post("/api/seeker/cv", data={"cv_file": (io.BytesIO(b"%PDF-1.4"), "cv.pdf")}, headers={"X-CSRF-Token": b["csrf_token"]}, content_type="multipart/form-data")
    assert ok.status_code == 200
    assert c.get(f"/cv/{uid}").status_code == 200
    assert c_snoop.get(f"/cv/{uid}").status_code == 403


def test_story_14_one_application_per_job(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db)
    _seed_user(db, role="seeker", email="app@np.org")
    c = app.test_client()
    _, b = _api_login(c, "app@np.org", "Password123!")
    r1 = c.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Pick me"}, headers={"X-CSRF-Token": b["csrf_token"]})
    r2 = c.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Again"}, headers={"X-CSRF-Token": b["csrf_token"]})
    assert r1.status_code == 201 and r2.status_code == 400


def test_story_15_employer_sees_only_own_applicants(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, owner_email="own@np.org")
    _seed_user(db, role="employer", email="rival@np.org")
    _seed_user(db, role="seeker", email="cand@np.org")
    c_seek, c_own, c_riv = app.test_client(), app.test_client(), app.test_client()
    _, bs = _api_login(c_seek, "cand@np.org", "Password123!")
    c_seek.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Hi"}, headers={"X-CSRF-Token": bs["csrf_token"]})
    _api_login(c_own, "own@np.org", "Password123!")
    _api_login(c_riv, "rival@np.org", "Password123!")
    assert c_own.get(f"/api/employer/jobs/{jid}/applicants").status_code == 200
    assert c_riv.get(f"/api/employer/jobs/{jid}/applicants").status_code == 403


def test_story_16_status_update_and_seeker_timeline(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, owner_email="e16@np.org")
    _seed_user(db, role="seeker", email="s16@np.org")
    cs, ce = app.test_client(), app.test_client()
    _, bs = _api_login(cs, "s16@np.org", "Password123!")
    _, be = _api_login(ce, "e16@np.org", "Password123!")
    aid = cs.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Hi"}, headers={"X-CSRF-Token": bs["csrf_token"]}).get_json()["application_id"]
    assert ce.post(f"/api/employer/applications/{aid}/status", json={"status": "Interview"}, headers={"X-CSRF-Token": be["csrf_token"]}).status_code == 200
    assert cs.get("/api/seeker/applications").get_json()["applications"][0]["status"] == "Interview"
    assert "Interview" in cs.get("/seeker/applications").get_data(as_text=True)


def test_seeker_can_find_and_open_notifications(ctx):
    app, db = ctx
    _seed_user(db, email="notify-nav@np.org")
    client = app.test_client()
    _api_login(client, "notify-nav@np.org", "Password123!")

    jobs_page = client.get("/jobs")
    assert b'href="/seeker/notifications"' in jobs_page.data
    notifications_page = client.get("/seeker/notifications")
    assert notifications_page.status_code == 200
    assert b"Notifications" in notifications_page.data


def test_story_17_keyword_search_title_skill_company(ctx):
    app, db = ctx
    _seed_employer_job(db, title="Data Analyst", skills=("PyTorch",), owner_email="e17a@np.org")
    _seed_employer_job(db, title="Frontend Dev", skills=("React",), owner_email="e17b@np.org")
    c = app.test_client()
    res = c.get("/api/jobs?q=PyTorch").get_json()
    assert res["total"] == 1 and res["jobs"][0]["title"] == "Data Analyst"


def test_story_18_combinable_filters(ctx):
    app, db = ctx
    _seed_employer_job(db, title="KTM Intern", loc="Kathmandu", jtype="Internship", min_exp=0, owner_email="e18a@np.org")
    _seed_employer_job(db, title="PKR Senior", loc="Pokhara", jtype="Full-time", min_exp=3, owner_email="e18b@np.org")
    c = app.test_client()
    res = c.get("/api/jobs?location=Kathmandu&type=Internship&max_exp=1").get_json()
    assert res["total"] == 1 and res["jobs"][0]["title"] == "KTM Intern"
def test_story_23_and_24_semantic_partial_credit_and_explanation(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, skills=("Python3",))
    _seed_user(db, role="seeker", email="m23@np.org")
    c = app.test_client()
    _, b = _api_login(c, "m23@np.org", "Password123!")
    c.post("/api/seeker/skills", json={"skill_name": "Python", "level": "Advanced"}, headers={"X-CSRF-Token": b["csrf_token"]})
    sem = c.get(f"/api/match/{jid}?mode=semantic").get_json()
    exp = sem["explanation"]
    assert "matched_skills" in exp and "partial_skills" in exp and "missing_skills" in exp
    assert len(exp["partial_skills"]) == 1

def test_story_20_save_list_and_unsave_jobs(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db)
    _seed_user(db, role="seeker", email="sv@np.org")
    c = app.test_client()
    _, b = _api_login(c, "sv@np.org", "Password123!")
    assert c.post(f"/api/jobs/{jid}/save", headers={"X-CSRF-Token": b["csrf_token"]}).get_json()["saved"] is True
    assert len(c.get("/api/seeker/saved").get_json()["jobs"]) == 1
    assert c.post(f"/api/jobs/{jid}/save", headers={"X-CSRF-Token": b["csrf_token"]}).get_json()["saved"] is False
    assert len(c.get("/api/seeker/saved").get_json()["jobs"]) == 0

def test_story_22_notifications_and_mark_read(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, owner_email="e22@np.org")
    _seed_user(db, role="seeker", email="s22@np.org")
    cs, ce = app.test_client(), app.test_client()
    _, bs = _api_login(cs, "s22@np.org", "Password123!")
    _, be = _api_login(ce, "e22@np.org", "Password123!")
    aid = cs.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Hi"}, headers={"X-CSRF-Token": bs["csrf_token"]}).get_json()["application_id"]
    employer_notifs = ce.get("/api/notifications").get_json()
    assert employer_notifs["unread_count"] == 1
    assert "new application" in employer_notifs["notifications"][0]["message"].lower()
    employer_page = ce.get("/employer/notifications")
    assert employer_page.status_code == 200
    assert b"/employer/notifications/1/read" in employer_page.data
    ce.post("/api/notifications/read-all", headers={"X-CSRF-Token": be["csrf_token"]})
    assert ce.get("/api/notifications").get_json()["unread_count"] == 0

    ce.post(f"/api/employer/applications/{aid}/status", json={"status": "Shortlisted"}, headers={"X-CSRF-Token": be["csrf_token"]})
    notifs = cs.get("/api/notifications").get_json()
    assert notifs["unread_count"] == 1
    cs.post("/api/notifications/read-all", headers={"X-CSRF-Token": bs["csrf_token"]})
    assert cs.get("/api/notifications").get_json()["unread_count"] == 0

def test_story_19_sort_and_pagination_keep_filters(ctx):
    app, db = ctx
    for idx in range(21):
        _seed_employer_job(db, title=f"Python Role {idx}", loc="Kathmandu", owner_email=f"e19_{idx}@np.org")
    c = app.test_client()
    p2 = c.get("/jobs?location=Kathmandu&sort=title_asc&page=2").get_data(as_text=True)
    assert "location=Kathmandu" in p2 and "sort=title_asc" in p2

def test_story_21_rule_based_match_five_weighted_scores(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, skills=("Python", "Flask"))
    _seed_user(db, role="seeker", email="m21@np.org")
    c = app.test_client()
    _, b = _api_login(c, "m21@np.org", "Password123!")
    c.post("/api/seeker/skills", json={"skill_name": "Python", "level": "Intermediate"}, headers={"X-CSRF-Token": b["csrf_token"]})
    m = c.get(f"/api/match/{jid}?mode=rules").get_json()
    assert 0 <= m["total"] <= 100
    assert m["skills"] + m["experience"] + m["education"] + m["location"] + m["preferences"] == m["total"]

def test_story_27_applicant_ranking_sorted_with_reasons(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, skills=("Python", "Flask"), owner_email="e27@np.org")
    _seed_user(db, role="seeker", email="strong@np.org", name="Strong Cand")
    _seed_user(db, role="seeker", email="weak@np.org", name="Weak Cand")
    c1, c2, ce = app.test_client(), app.test_client(), app.test_client()
    _, b1 = _api_login(c1, "strong@np.org", "Password123!")
    _, b2 = _api_login(c2, "weak@np.org", "Password123!")
    c1.post("/api/seeker/skills", json={"skill_name": "Python", "level": "Advanced"}, headers={"X-CSRF-Token": b1["csrf_token"]})
    c1.post("/api/seeker/skills", json={"skill_name": "Flask", "level": "Advanced"}, headers={"X-CSRF-Token": b1["csrf_token"]})
    c1.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Strong"}, headers={"X-CSRF-Token": b1["csrf_token"]})
    c2.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Weak"}, headers={"X-CSRF-Token": b2["csrf_token"]})
    _api_login(ce, "e27@np.org", "Password123!")
    ranked = ce.get(f"/api/employer/jobs/{jid}/rank?mode=rules").get_json()["applicants"]
    assert ranked[0]["candidate_name"] == "Strong Cand"
    assert ranked[0]["match"]["total"] >= ranked[1]["match"]["total"]

def test_story_26_employer_dashboard_counts(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db, owner_email="e26@np.org")
    _seed_user(db, role="seeker", email="s26@np.org")
    cs, ce = app.test_client(), app.test_client()
    _, bs = _api_login(cs, "s26@np.org", "Password123!")
    cs.post(f"/api/jobs/{jid}/apply", json={"cover_note": "Hi"}, headers={"X-CSRF-Token": bs["csrf_token"]})
    _api_login(ce, "e26@np.org", "Password123!")
    dash = ce.get("/api/employer/dashboard").get_json()
    assert dash["stats"]["open_jobs"] == 1 and dash["stats"]["total_applicants"] == 1

def test_story_25_skill_guidance_missing_skills(ctx):
    app, db = ctx
    _seed_employer_job(db, skills=("Python", "Docker", "Kubernetes"))
    _seed_user(db, role="seeker", email="g25@np.org")
    c = app.test_client() 
    _, b = _api_login(c, "g25@np.org", "Password123!")
    c.post("/api/seeker/skills", json={"skill_name": "Python", "level": "Advanced"}, headers={"X-CSRF-Token": b["csrf_token"]})
    guidance = c.get("/api/seeker/guidance?mode=rules").get_json()
    names = [s["skill"] for s in guidance["suggestions"]]
    assert "Docker" in names and "Kubernetes" in names and "Python" not in names

def test_story_30_admin_moderation_and_audit_logs(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db)
    ca = app.test_client()
    _, ba = _api_login(ca, "admin@jobmart.np", "AdminPass123!")
    res = ca.post(f"/api/admin/jobs/{jid}/moderate", json={"status": "removed", "reason": "Spam"}, headers={"X-CSRF-Token": ba["csrf_token"]})
    assert res.status_code == 200
    mod = ca.get("/api/admin/moderation").get_json()
    assert mod["jobs"][0]["status"] == "removed"
    assert any(l["action"] == "moderate_job_removed" for l in mod["audit_logs"])
def test_story_29_admin_user_search_and_deactivate(ctx):
    app, db = ctx
    uid = _seed_user(db, role="seeker", email="target@np.org", name="Target User")
    ca = app.test_client()
    _, ba = _api_login(ca, "admin@jobmart.np", "AdminPass123!")
    assert len(ca.get("/api/admin/users?q=Target").get_json()["users"]) >= 1
    assert ca.post(f"/api/admin/users/{uid}/toggle", json={"active": False}, headers={"X-CSRF-Token": ba["csrf_token"]}).status_code == 200
    assert _api_login(app.test_client(), "target@np.org", "Password123!")[0].status_code == 401

def test_story_28_evaluation_metrics_and_ablation(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db)
    uid = _seed_user(db, role="seeker", email="ev@np.org")
    ca = app.test_client()
    _, ba = _api_login(ca, "admin@jobmart.np", "AdminPass123!")
    assert ca.get("/api/admin/evaluation/report").get_json()["status"] == "waiting_for_data"
    ca.post(
        "/api/admin/evaluation/taxonomy",
        json={"csv_text": "source_skill,target_skill,relation_type,similarity_weight,source_standard\nFlask,Django,sibling,0.75,ESCO"},
        headers={"X-CSRF-Token": ba["csrf_token"]},
    )
    ca.post(
        "/api/admin/evaluation/pairs",
        json={"csv_text": f"job_id,candidate_user_id,relevance_label,notes,labeled_by\n{jid},{uid},2,Great,Group5"},
        headers={"X-CSRF-Token": ba["csrf_token"]},
    )
    rep = ca.get("/api/admin/evaluation/report").get_json()
    assert rep["status"] == "ready" and "hybrid" in rep["modes"] and rep["modes"]["hybrid"]["ndcg@3"] == 1.0


def test_job_reporting_submission_duplicate_and_admin_moderation(ctx):
    app, db = ctx
    _, _, jid = _seed_employer_job(db)
    seeker_id = _seed_user(
        db,
        role="seeker",
        email="reporter@np.org",
        name="Reporter",
    )

    seeker = app.test_client()
    login, session = _api_login(seeker, "reporter@np.org", "Password123!")
    assert login.status_code == 200

    job_detail = seeker.get(f"/jobs/{jid}")
    assert job_detail.status_code == 200
    assert b"Report this job" in job_detail.get_data()

    company = next(company for company in db.companies if company["id"] == db.jobs[0]["company_id"])
    original_owner_id = company["owner_id"]
    company["owner_id"] = seeker_id
    owner_detail = seeker.get(f"/jobs/{jid}")
    assert b"Report this job" in owner_detail.get_data()
    company["owner_id"] = original_owner_id

    response = seeker.post(
        f"/jobs/{jid}/report",
        data={
            "_csrf_token": session["csrf_token"],
            "reason": "Scam or fraudulent activity",
            "description": "The employer requested a registration fee.",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert len(db.job_reports) == 1
    report = db.job_reports[0]
    assert report["reporter_id"] == seeker_id
    assert report["evidence_url"] == ""
    assert len(db.admin_alerts) == 1
    assert db.admin_alerts[0]["priority"] == "high"
    assert db.admin_alerts[0]["category"] == "moderation"

    duplicate = seeker.post(
        f"/jobs/{jid}/report",
        data={
            "_csrf_token": session["csrf_token"],
            "reason": "Other",
            "description": "A duplicate report attempt.",
        },
    )
    assert duplicate.status_code == 302
    assert len(db.job_reports) == 1

    admin = app.test_client()
    admin_login, admin_session = _api_login(
        admin,
        "admin@jobmart.np",
        "AdminPass123!",
    )
    assert admin_login.status_code == 200
    assert admin.get("/admin/reports").status_code == 200
    assert admin.get(f"/admin/reports/{report['id']}").status_code == 200

    investigating = admin.post(
        f"/admin/reports/{report['id']}/status",
        data={
            "_csrf_token": admin_session["csrf_token"],
            "status": "investigating",
            "admin_notes": "Initial review started.",
        },
    )
    assert investigating.status_code == 302
    assert db.job_reports[0]["status"] == "investigating"

    remove = admin.post(
        f"/admin/reports/{report['id']}/remove-job",
        data={
            "_csrf_token": admin_session["csrf_token"],
            "admin_notes": "Confirmed fraudulent listing.",
        },
    )
    assert remove.status_code == 302
    assert db.job_reports[0]["status"] == "resolved"
    assert next(job for job in db.jobs if job["id"] == jid)["status"] == "removed"


def test_job_reporting_rejects_owner_and_unauthorized_admin_access(ctx):
    app, db = ctx
    employer_id, _, jid = _seed_employer_job(db)

    employer = app.test_client()
    login, session = _api_login(
        employer,
        "emp@co.np",
        "Password123!",
    )
    assert login.status_code == 200
    employer_detail = employer.get(f"/jobs/{jid}")
    assert employer_detail.status_code == 200
    assert b"Report this job" not in employer_detail.get_data()

    seeker_id = _seed_user(
        db,
        role="seeker",
        email="unauthorized@np.org",
        name="Unauthorized",
    )
    seeker = app.test_client()
    seeker_login, _ = _api_login(
        seeker,
        "unauthorized@np.org",
        "Password123!",
    )
    assert seeker_login.status_code == 200
    assert seeker.get("/admin/reports").status_code in (403, 302)

    assert employer_id != seeker_id
