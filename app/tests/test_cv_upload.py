from io import BytesIO

import pytest
from flask import Flask

from app.controllers.cv_controller import CVController
from app.routes.cv_routes import CVRoutes


class FakeModel:
    def save(self, user_id, original_name, stored_name):
        return 1


@pytest.fixture
def client(tmp_path):
    app = Flask(__name__)
    app.secret_key = "test"
    controller = CVController(FakeModel(), str(tmp_path))
    app.register_blueprint(CVRoutes(controller).blueprint)
    return app.test_client()


def login(client):
    with client.session_transaction() as s:
        s["user_id"] = 7


def upload(client, content, name):
    return client.post("/api/cv", data={"cv": (BytesIO(content), name)})


def test_login_required(client):
    assert upload(client, b"%PDF-1.4", "a.pdf").status_code == 401


@pytest.mark.parametrize("content,name,status", [
    (b"%PDF-1.4", "a.pdf", 201),
    (b"PK\x03\x04data", "a.docx", 201),
    (b"hello", "a.txt", 400),
    (b"not a pdf", "a.pdf", 400),
    (b"%PDF-" + b"0" * (2 * 1024 * 1024), "big.pdf", 413),
])
def test_upload_rules(client, content, name, status):
    login(client)
    assert upload(client, content, name).status_code == status
