import io
import zipfile

import pytest


@pytest.fixture
def candidate_client(tmp_path, monkeypatch):
    from app import create_app
    from app.models.candidate_profile import CandidateProfile

    monkeypatch.setattr(
        CandidateProfile, "get_cv_by_user", classmethod(lambda cls, user_id: None)
    )
    saved = []
    monkeypatch.setattr(
        CandidateProfile,
        "save_cv",
        classmethod(
            lambda cls, user_id, filename, original_name, size: saved.append(
                (user_id, filename, original_name, size)
            )
        ),
    )

    app = create_app(init_db=False)
    app.config.update(TESTING=True, CV_UPLOAD_FOLDER=str(tmp_path))
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(user_id=8, role="candidate", csrf_token="token")
    return client, tmp_path, saved


def test_candidate_uploads_pdf_with_random_storage_name(candidate_client):
    client, folder, saved = candidate_client

    response = client.post(
        "/cv",
        data={
            "csrf_token": "token",
            "cv": (io.BytesIO(b"%PDF-1.7 sample"), "My Resume.pdf"),
        },
    )

    assert response.status_code == 302
    assert len(saved) == 1
    user_id, stored_name, original_name, size = saved[0]
    assert user_id == 8
    assert stored_name.endswith(".pdf")
    assert stored_name != original_name
    assert original_name == "My_Resume.pdf"
    assert size == len(b"%PDF-1.7 sample")
    assert (folder / stored_name).read_bytes() == b"%PDF-1.7 sample"


def test_candidate_cv_page_renders(candidate_client):
    client, _, _ = candidate_client

    response = client.get("/cv")

    assert response.status_code == 200
    assert b"Upload CV" in response.data


def test_candidate_uploads_valid_docx(candidate_client):
    client, folder, saved = candidate_client
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        archive.writestr("word/document.xml", "<document/>")

    response = client.post(
        "/cv",
        data={
            "csrf_token": "token",
            "cv": (io.BytesIO(content.getvalue()), "resume.docx"),
        },
    )

    assert response.status_code == 302
    assert saved[0][1].endswith(".docx")
    assert (folder / saved[0][1]).read_bytes() == content.getvalue()


@pytest.mark.parametrize(
    ("name", "data"),
    (
        ("resume.exe", b"%PDF-1.7 sample"),
        ("resume.pdf", b"not a PDF"),
        ("resume.docx", b"not a Word document"),
    ),
)
def test_candidate_rejects_unsupported_or_mismatched_cv(candidate_client, name, data):
    client, folder, saved = candidate_client

    response = client.post(
        "/cv",
        data={"csrf_token": "token", "cv": (io.BytesIO(data), name)},
    )

    assert response.status_code == 302
    assert saved == []
    assert list(folder.iterdir()) == []


def test_candidate_rejects_cv_larger_than_limit(candidate_client):
    client, folder, saved = candidate_client

    response = client.post(
        "/cv",
        data={
            "csrf_token": "token",
            "cv": (io.BytesIO(b"%PDF-" + b"x" * (5 * 1024 * 1024)), "large.pdf"),
        },
    )

    assert response.status_code == 302
    assert saved == []
    assert list(folder.iterdir()) == []


def test_employers_cannot_manage_candidate_cv(candidate_client):
    client, _, _ = candidate_client
    with client.session_transaction() as session:
        session["role"] = "employer"

    response = client.get("/cv")

    assert response.status_code == 403


def test_candidate_downloads_only_their_stored_cv(candidate_client, monkeypatch):
    from app.models.candidate_profile import CandidateProfile

    client, folder, _ = candidate_client
    stored_name = "a" * 32 + ".pdf"
    (folder / stored_name).write_bytes(b"%PDF-1.7 sample")
    monkeypatch.setattr(
        CandidateProfile,
        "get_cv_by_user",
        classmethod(
            lambda cls, user_id: {
                "cv_filename": stored_name,
                "cv_original_name": "resume.pdf",
            }
        ),
    )

    response = client.get("/cv/download")

    assert response.status_code == 200
    assert response.data == b"%PDF-1.7 sample"
    assert response.headers["Cache-Control"] == "private, no-store"
