import pytest

from app.models.job import Job


class FakeStatusCursor:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.statements = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params):
        self.statements.append((query, params))

    def fetchone(self):
        return next(self.rows)


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor
        self.commits = 0
        self.rollbacks = 0
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


class FakeJobDatabase:
    def __init__(self):
        self.count_query = ""
        self.count_params = ()

    def fetch_one(self, query, params):
        self.count_query = query
        self.count_params = params
        return {"total": 1}

    def fetch_all(self, query, params):
        return []


@pytest.mark.parametrize(
    ("level", "fragment", "params"),
    (
        ("Entry", "BETWEEN %s AND %s", (0, 2)),
        ("Senior", "j.experience_required >= %s", (6,)),
    ),
)
def test_job_search_applies_database_experience_ranges(level, fragment, params):
    model = Job()
    model.db = FakeJobDatabase()

    model.search_open(experience_level=level)

    assert fragment in model.db.count_query
    assert model.db.count_params == params


def test_applicant_status_update_is_employer_scoped(monkeypatch):
    from app import create_app
    from app.controllers.applicant_controller import ApplicantController
    from app.models.application import Application

    calls = []

    def find_owned_applicant(self, job_id, application_id):
        calls.append(("ownership", job_id, application_id, self.get_current_user_id()))
        return {"application_id": application_id}

    def update_status(self, application_id, job_id, employer_id, status):
        calls.append(("update", application_id, job_id, employer_id, status))
        return {"id": application_id, "status": status}

    monkeypatch.setattr(
        ApplicantController, "_get_owned_applicant_or_404", find_owned_applicant
    )
    monkeypatch.setattr(Application, "update_status", update_status)

    app = create_app(init_db=False)
    app.config["TESTING"] = True
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(user_id=12, role="employer", csrf_token="token")

    response = client.post(
        "/employer/jobs/4/applicants/9/status",
        data={"csrf_token": "token", "status": "shortlisted"},
    )

    assert response.status_code == 302
    assert calls == [
        ("ownership", 4, 9, 12),
        ("update", 9, 4, 12, "shortlisted"),
    ]


def test_applicant_status_rejects_unrecognized_values(monkeypatch):
    from app import create_app
    from app.controllers.applicant_controller import ApplicantController
    from app.models.application import Application

    calls = []
    monkeypatch.setattr(
        ApplicantController,
        "_get_owned_applicant_or_404",
        lambda self, job_id, application_id: {"application_id": application_id},
    )
    monkeypatch.setattr(
        Application,
        "update_status",
        lambda *args: calls.append(args),
    )

    app = create_app(init_db=False)
    app.config["TESTING"] = True
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(user_id=12, role="employer", csrf_token="token")

    response = client.post(
        "/employer/jobs/4/applicants/9/status",
        data={"csrf_token": "token", "status": "Pending"},
    )

    assert response.status_code == 302
    assert calls == []


def test_status_change_and_history_are_committed_together(monkeypatch):
    from app.database import Database

    cursor = FakeStatusCursor(
        [
            {"id": 9, "status": "submitted", "status_updated_at": None},
            {"id": 9, "status": "shortlisted", "status_updated_at": "2026-01-01"},
        ]
    )
    connection = FakeConnection(cursor)
    monkeypatch.setattr(
        Database, "_Database__get_connection", lambda self: connection
    )

    result = Database().update_application_status(9, 4, 12, "shortlisted")

    assert result["status"] == "shortlisted"
    assert connection.commits == 1
    assert connection.rollbacks == 0
    assert connection.closed
    assert len(cursor.statements) == 4
    assert cursor.statements[0][1] == (9, 4, 12)
    assert cursor.statements[2][0].startswith("INSERT INTO application_status_history")
