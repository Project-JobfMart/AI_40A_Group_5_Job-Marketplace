"""Model tests against a REAL MySQL/MariaDB. Skipped unless RUN_DB_TESTS=1 and MYSQL_DB ends with '_test'."""
import os
import uuid

import pymysql
import pytest

pytestmark = pytest.mark.skipif(os.environ.get("RUN_DB_TESTS") != "1", reason="needs MySQL (RUN_DB_TESTS=1)")


@pytest.fixture(scope="module")
def db():
    import config
    from app import create_app
    if not config.MYSQL_DB.endswith("_test"):
        pytest.skip("Refusing to run on a database whose name does not end with _test")
    create_app(init_db=True)
    from app.database import Database
    return Database()


@pytest.fixture()
def world(db):
    """A candidate, an employer with a company, and an open job (unique per test)."""
    from werkzeug.security import generate_password_hash
    tag = uuid.uuid4().hex[:8]
    emp = db.execute("INSERT INTO users (name,email,password,role,email_verified) VALUES (%s,%s,%s,'employer',1)",
                     ("Emp", f"e{tag}@x.np", generate_password_hash("x")))[0]
    db.execute("INSERT INTO company_profiles (user_id, company_name) VALUES (%s, 'Himal Tech')", (emp,))
    cand = db.execute("INSERT INTO users (name,email,password,role,email_verified) VALUES (%s,%s,%s,'candidate',1)",
                      ("Cand", f"c{tag}@x.np", generate_password_hash("x")))[0]
    job = db.execute("INSERT INTO jobs (employer_id,title,description,location,job_type,status) "
                     "VALUES (%s,'Junior Python Developer','d','Kathmandu','Full-time','open')", (emp,))[0]
    return {"emp": emp, "cand": cand, "job": job, "db": db}


def model():
    from app.models.application import Application
    return Application()


def test_ensure_table_is_idempotent(db):
    model().ensure_table(); model().ensure_table()
    assert db.fetch_one("SHOW TABLES LIKE 'applications'")


def test_create_and_find(world):
    m = model()
    app_id = m.create(world["job"], world["cand"], "Hello")
    row = m.find_for_candidate_job(world["cand"], world["job"])
    assert row["id"] == app_id and row["status"] == "submitted" and row["cover_note"] == "Hello"


def test_unique_key_blocks_duplicates_with_error_1062(world):
    m = model()
    m.create(world["job"], world["cand"], None)
    with pytest.raises(pymysql.err.IntegrityError) as exc:
        m.create(world["job"], world["cand"], None)
    assert exc.value.args[0] == 1062
    assert world["db"].fetch_one("SELECT COUNT(*) c FROM applications WHERE job_id=%s", (world["job"],))["c"] == 1


def test_list_counts_filter_and_paging(world):
    m, db = model(), world["db"]
    jobs = [world["job"]]
    for i in range(2):
        jobs.append(db.execute("INSERT INTO jobs (employer_id,title,description,location,job_type,status) "
                               "VALUES (%s,%s,'d','Pokhara','Remote','open')", (world["emp"], f"Role {i}"))[0])
    for j in jobs:
        m.create(j, world["cand"], None)
    db.execute("UPDATE applications SET status='hired' WHERE job_id=%s AND candidate_id=%s", (jobs[0], world["cand"]))
    rows, total = m.list_for_candidate(world["cand"], "", 1, 2)
    assert total == 3 and len(rows) == 2 and rows[0]["company_name"] == "Himal Tech"
    assert len(m.list_for_candidate(world["cand"], "", 2, 2)[0]) == 1
    assert m.list_for_candidate(world["cand"], "hired")[1] == 1
    counts = m.counts_by_status(world["cand"])
    assert counts["hired"] == 1 and counts["submitted"] == 2 and sum(counts.values()) == 3


def test_deleting_a_job_removes_its_applications(world):
    m, db = model(), world["db"]
    m.create(world["job"], world["cand"], None)
    db.execute("DELETE FROM jobs WHERE id=%s", (world["job"],))
    assert m.find_for_candidate_job(world["cand"], world["job"]) is None
