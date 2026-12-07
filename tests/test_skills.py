"""User Story 8 - Skills Management (AAKASH BARAL).

Uses the real create_app() with a temporary SQLite database, like test/test_app.py.
Run with:  python -m pytest tests/test_skills.py -v
"""
import pymysql
import pytest

import config
from app import create_app
from app import database as app_database
from app.models.skill import Skill


def mysql_unavailable(**kwargs):
    raise pymysql.OperationalError("SQLite test")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        config, "SQLITE_DATABASE", str(tmp_path / "test.db"), raising=False
    )
    monkeypatch.setattr(app_database.pymysql, "connect", mysql_unavailable)
    app = create_app()
    app.config.update(TESTING=True)
    assert "skills" in app.blueprints

    with app.test_client() as client:
        yield client


def login(client, user_id=1, role="job_seeker"):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["role"] = role


def token(client):
    client.get("/")  # any request makes the app issue a CSRF token
    with client.session_transaction() as session:
        return session["csrf_token"]


def add(client, name, level="beginner", csrf=None):
    return client.post(
        "/job-seeker/skills/add",
        data={"csrf_token": csrf or token(client), "name": name, "level": level},
    )


def names(user_id=1):
    return [row["name"] for row in Skill.list_for_user(user_id)]


# ---------------------------------------------------------------- access
def test_visitor_is_sent_to_login(client):
    response = client.get("/job-seeker/skills")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_employer_cannot_open_skills_page(client):
    login(client, role="employer")
    assert client.get("/job-seeker/skills").status_code == 403


def test_post_without_csrf_token_is_rejected(client):
    login(client)
    response = client.post(
        "/job-seeker/skills/add", data={"name": "Python", "level": "beginner"}
    )
    assert response.status_code == 403


# ---------------------------------------------------------------- list / add
def test_new_job_seeker_sees_empty_state(client):
    login(client)
    response = client.get("/job-seeker/skills")
    assert response.status_code == 200
    assert b"You have not added any skills yet." in response.data
    assert b'href="/job-seeker/skills"' in response.data


def test_job_seeker_can_add_a_skill(client):
    login(client)
    response = add(client, "Python", "advanced")
    assert response.status_code == 302
    assert names() == ["Python"]
    assert Skill.list_for_user(1)[0]["level"] == "advanced"
    assert b"Python" in client.get("/job-seeker/skills").data


def test_extra_spaces_are_cleaned_up(client):
    login(client)
    add(client, "   Project    Management  ")
    assert names() == ["Project Management"]


def test_duplicate_skill_is_rejected_ignoring_case(client):
    login(client)
    add(client, "Python")
    add(client, "  python ")
    assert names() == ["Python"]


@pytest.mark.parametrize(
    "name,level",
    [
        ("", "beginner"),
        ("   ", "beginner"),
        ("<script>alert(1)</script>", "beginner"),
        ("x" * 51, "beginner"),
        ("Python", "wizard"),
        ("Python", ""),
    ],
)
def test_invalid_skill_is_not_saved(client, name, level):
    login(client)
    add(client, name, level)
    assert names() == []


def test_skill_limit_is_enforced(client):
    login(client)
    csrf = token(client)
    for number in range(Skill.MAX_PER_USER):
        add(client, f"Skill {number}", csrf=csrf)
    add(client, "One too many", csrf=csrf)
    assert len(names()) == Skill.MAX_PER_USER
    assert "One too many" not in names()


# ---------------------------------------------------------------- edit
def test_job_seeker_can_edit_a_skill(client):
    login(client)
    add(client, "Pyton", "beginner")
    skill_id = Skill.list_for_user(1)[0]["id"]
    response = client.post(
        f"/job-seeker/skills/{skill_id}/edit",
        data={"csrf_token": token(client), "name": "Python", "level": "expert"},
    )
    assert response.status_code == 302
    updated = Skill.find_for_user(1, skill_id)
    assert (updated["name"], updated["level"]) == ("Python", "expert")


def test_cannot_rename_a_skill_to_an_existing_one(client):
    login(client)
    add(client, "Python")
    add(client, "SQL")
    sql_id = [r["id"] for r in Skill.list_for_user(1) if r["name"] == "SQL"][0]
    client.post(
        f"/job-seeker/skills/{sql_id}/edit",
        data={"csrf_token": token(client), "name": "python", "level": "beginner"},
    )
    assert sorted(names()) == ["Python", "SQL"]


# ---------------------------------------------------------------- delete
def test_job_seeker_can_delete_a_skill(client):
    login(client)
    add(client, "Python")
    skill_id = Skill.list_for_user(1)[0]["id"]
    response = client.post(
        f"/job-seeker/skills/{skill_id}/delete", data={"csrf_token": token(client)}
    )
    assert response.status_code == 302
    assert names() == []


# ---------------------------------------------------------------- privacy
def test_skills_are_private_to_each_user(client):
    login(client, user_id=1)
    add(client, "Python")

    # A different person uses a different browser, so a separate client/session.
    other = client.application.test_client()
    login(other, user_id=2)
    page = other.get("/job-seeker/skills")
    assert b"Python" not in page.data
    assert b"You have not added any skills yet." in page.data
    assert names(2) == []


def test_user_cannot_edit_or_delete_another_users_skill(client):
    login(client, user_id=1)
    add(client, "Python", "beginner")
    skill_id = Skill.list_for_user(1)[0]["id"]

    login(client, user_id=2)
    csrf = token(client)
    edit = client.post(
        f"/job-seeker/skills/{skill_id}/edit",
        data={"csrf_token": csrf, "name": "Hacked", "level": "expert"},
    )
    delete = client.post(
        f"/job-seeker/skills/{skill_id}/delete", data={"csrf_token": csrf}
    )
    assert edit.status_code == 404
    assert delete.status_code == 404
    unchanged = Skill.find_for_user(1, skill_id)
    assert (unchanged["name"], unchanged["level"]) == ("Python", "beginner")
