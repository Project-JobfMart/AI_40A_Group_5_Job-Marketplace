import datetime
import os
import sys

import pymysql
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class FakeApplications:
    """In-memory stand-in for app.models.application.Application (no database needed)."""

    def __init__(self):
        self.jobs = {1: {"id": 1, "title": "Junior Python Developer", "status": "open", "company_name": "Himal Tech"},
                     2: {"id": 2, "title": "Old Role", "status": "closed", "company_name": "Koshi Analytics"}}
        self.rows = []

    def ensure_table(self):
        pass

    def job_for_apply(self, job_id):
        return self.jobs.get(job_id)

    def create(self, job_id, candidate_id, note):
        if any(r["job_id"] == job_id and r["candidate_id"] == candidate_id for r in self.rows):
            raise pymysql.err.IntegrityError(1062, "Duplicate entry")
        now = datetime.datetime(2026, 12, 10, 9, 30, len(self.rows))
        self.rows.append({"id": len(self.rows) + 1, "job_id": job_id, "candidate_id": candidate_id, "cover_note": note,
                          "status": "submitted", "applied_at": now, "updated_at": now})
        return len(self.rows)

    def find_for_candidate_job(self, candidate_id, job_id):
        return next((r for r in self.rows if r["candidate_id"] == candidate_id and r["job_id"] == job_id), None)

    def counts_by_status(self, candidate_id):
        from app.application_rules import STATUSES
        c = {s: 0 for s in STATUSES}
        for r in self.rows:
            if r["candidate_id"] == candidate_id:
                c[r["status"]] += 1
        return c

    def list_for_candidate(self, candidate_id, status="", page=1, per_page=10):
        mine = [r for r in self.rows if r["candidate_id"] == candidate_id and (not status or r["status"] == status)]
        mine.sort(key=lambda r: -r["id"])
        out = []
        for r in mine[(page - 1) * per_page: page * per_page]:
            j = self.jobs[r["job_id"]]
            out.append({**r, "title": j["title"], "location": "Kathmandu", "job_status": j["status"],
                        "company_name": j["company_name"]})
        return out, len(mine)


@pytest.fixture()
def fake(monkeypatch):
    f = FakeApplications()
    monkeypatch.setattr("app.controllers.application.Application", lambda: f)
    return f


@pytest.fixture()
def client(fake):
    from app import create_app
    app = create_app(init_db=False)
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def login_as(client, role="candidate", user_id=7):
    with client.session_transaction() as s:
        s.update(user_id=user_id, user_name="Test", user_email="t@x.np", role=role, csrf_token="tok")


def api_post(client, url, json=None):
    return client.post(url, json=json if json is not None else {}, headers={"X-CSRF-Token": "tok"})
