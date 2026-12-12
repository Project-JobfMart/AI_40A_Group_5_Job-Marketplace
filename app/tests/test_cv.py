import pytest
from conftest import login, upload


@pytest.mark.parametrize("name,data,status", [
    ("cv.pdf", b"%PDF-1.4", 201),
    ("cv.exe", b"MZ", 400),
    ("fake.pdf", b"hello", 400),
    ("fake.docx", b"hello", 400),
    ("big.pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024), 413),
])
def test_upload_validation(client, name, data, status):
    login(client)
    assert upload(client, name, data).status_code == status


def test_replace_and_download(client):
    login(client)
    upload(client)
    upload(client, "new.pdf", b"%PDF-new")
    assert client.get("/api/cv").json["name"] == "new.pdf"
    res = client.get("/api/cv/file?download=1")
    assert res.data == b"%PDF-new"
    assert "attachment" in res.headers["Content-Disposition"]


def test_employer_sees_cv_only_after_application(client):
    login(client)
    upload(client)
    login(client, 2, "employer")
    assert client.get("/api/applications/1/cv").status_code == 404
    login(client)
    client.post("/api/jobs/1/apply")
    login(client, 2, "employer")
    assert client.get("/api/applications/1/cv/file").status_code == 200
    login(client, 3, "employer")
    assert client.get("/api/applications/1/cv/file").status_code == 403
