import io
import pytest
from app import create_app, seed


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "UPLOAD_FOLDER": str(tmp_path),
                      "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        seed()
        yield app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, user_id=1, role="seeker"):
    with client.session_transaction() as s:
        s.update(user_id=user_id, role=role)


def upload(client, name="cv.pdf", data=b"%PDF-1.4 test"):
    return client.post("/api/cv", data={"cv": (io.BytesIO(data), name)})
