import io, os, uuid, zipfile
from flask import Blueprint, abort, current_app, jsonify, request, send_from_directory, session
from .auth import role_required
from .models import db, CV, Application

bp = Blueprint("cv", __name__, url_prefix="/api")
MAX_SIZE = 5 * 1024 * 1024


def valid_content(ext, data):
    if ext == "pdf":
        return data.startswith(b"%PDF-")
    try:
        return "word/document.xml" in zipfile.ZipFile(io.BytesIO(data)).namelist()
    except zipfile.BadZipFile:
        return False


def info(cv, url):
    return jsonify(name=cv.filename, size=cv.size, date=cv.uploaded_at.isoformat(), url=url)


def send(cv):
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"], cv.stored_name,
        download_name=cv.filename, as_attachment="download" in request.args)


@bp.post("/cv")
@role_required("seeker")
def upload():
    file = request.files.get("cv")
    if not file or not file.filename:
        return jsonify(error="Choose a file to upload."), 400
    ext = file.filename.rsplit(".", 1)[-1].lower()
    data = file.read()
    if len(data) > MAX_SIZE:
        return jsonify(error="File is too large. The maximum size is 5 MB."), 413
    if ext not in ("pdf", "docx") or not valid_content(ext, data):
        return jsonify(error="Unsupported format. Choose a PDF or DOCX file."), 400

    folder = current_app.config["UPLOAD_FOLDER"]
    stored = f"{uuid.uuid4().hex}.{ext}"
    with open(os.path.join(folder, stored), "wb") as out:
        out.write(data)
    cv = db.session.get(CV, session["user_id"])
    old = cv.stored_name if cv else None
    cv = cv or CV(user_id=session["user_id"])
    cv.filename = os.path.basename(file.filename)[-255:]
    cv.stored_name, cv.size = stored, len(data)
    db.session.add(cv)
    db.session.commit()
    if old and os.path.exists(os.path.join(folder, old)):
        os.remove(os.path.join(folder, old))
    return info(cv, "/api/cv/file"), 201


@bp.get("/cv")
@role_required("seeker")
def mine():
    cv = db.get_or_404(CV, session["user_id"])
    return info(cv, "/api/cv/file")


@bp.get("/cv/file")
@role_required("seeker")
def my_file():
    return send(db.get_or_404(CV, session["user_id"]))


def applicant_cv(app_id):
    application = db.get_or_404(Application, app_id)
    if application.job.employer_id != session["user_id"]:
        abort(403)
    return db.get_or_404(CV, application.user_id)


@bp.get("/applications/<int:app_id>/cv")
@role_required("employer")
def applicant_info(app_id):
    return info(applicant_cv(app_id), f"/api/applications/{app_id}/cv/file")


@bp.get("/applications/<int:app_id>/cv/file")
@role_required("employer")
def applicant_file(app_id):
    return send(applicant_cv(app_id))
