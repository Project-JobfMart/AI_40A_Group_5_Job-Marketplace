"""OOP ProfileRouter Blueprint (Stories 7, 8, 9, 13 HTML & JSON APIs)."""

import os
import uuid

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from app.controllers.auth_controller import login_required, role_required
from app.controllers.profile_controller import COMPANY_SIZE_OPTIONS, ProfileController

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_IMAGE_BYTES = 2 * 1024 * 1024
PROFILE_IMAGE_DIR = "uploads/profile"


def _save_profile_image(file_storage, prefix):
    """Validate and save an uploaded picture. Returns (ok, message, relative_path)."""
    if not file_storage or not file_storage.filename:
        return False, "Please choose a picture first.", None

    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return False, "Unsupported file format. Upload a PNG, JPG or WEBP picture.", None

    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > MAX_IMAGE_BYTES:
        return False, "Picture exceeds the 2 MB limit. Choose a smaller picture.", None

    folder = os.path.join(current_app.root_path, "static", "uploads", "profile")
    os.makedirs(folder, exist_ok=True)

    filename = f"{prefix}_{uuid.uuid4().hex[:12]}.{ext}"
    file_storage.save(os.path.join(folder, filename))
    return True, "", f"{PROFILE_IMAGE_DIR}/{filename}"


def _remove_old_image(relative_path):
    """Delete a previously uploaded picture if it is inside the profile uploads folder."""
    if not relative_path or not str(relative_path).startswith(PROFILE_IMAGE_DIR + "/"):
        return
    full_path = os.path.join(current_app.root_path, "static", *str(relative_path).split("/"))
    try:
        if os.path.isfile(full_path):
            os.remove(full_path)
    except OSError:
        pass


class ProfileRouter:
    """Encapsulates seeker profile/skills/CV and employer company profile routes."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("profile", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        # HTML routes
        bp.add_url_rule("/seeker/profile", view_func=self.seeker_profile, methods=["GET", "POST"])
        bp.add_url_rule("/seeker/skills", view_func=self.add_skill, methods=["POST"])
        bp.add_url_rule(
            "/seeker/skills/<int:skill_id>/delete",
            view_func=self.remove_skill,
            methods=["POST"],
        )
        bp.add_url_rule("/seeker/cv", view_func=self.upload_cv, methods=["POST"])
        bp.add_url_rule("/seeker/photo", view_func=self.upload_photo, methods=["POST"])
        bp.add_url_rule("/cv/<int:user_id>", view_func=self.download_cv, methods=["GET"])
        bp.add_url_rule("/cv/<int:user_id>/view", view_func=self.view_cv, methods=["GET"])
        bp.add_url_rule("/employer/company", view_func=self.employer_company, methods=["GET", "POST"])
        bp.add_url_rule("/employer/company/logo", view_func=self.upload_logo, methods=["POST"])

        # JSON APIs (Stories 7, 8, 9, 13)
        bp.add_url_rule("/api/seeker/profile", view_func=self.api_seeker_profile, methods=["GET", "POST"])
        bp.add_url_rule("/api/seeker/skills", view_func=self.api_skills, methods=["GET", "POST"])
        bp.add_url_rule(
            "/api/seeker/skills/<int:skill_id>",
            view_func=self.api_delete_skill,
            methods=["DELETE"],
        )
        bp.add_url_rule("/api/seeker/cv", view_func=self.api_upload_cv, methods=["POST"])
        bp.add_url_rule("/api/employer/company", view_func=self.api_employer_company, methods=["GET", "POST"])

    @role_required("seeker")
    def seeker_profile(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        if request.method == "POST":
            ok, msg = ctrl.save_seeker_profile(
                user_id=uid,
                headline=request.form.get("headline", ""),
                education=request.form.get("education", "Bachelors"),
                experience_years=request.form.get("experience_years", 0),
                location=request.form.get("location", "Kathmandu"),
                job_types=request.form.getlist("job_types"),
                min_salary_npr=request.form.get("min_salary_npr", 0),
                remote_preferred=bool(request.form.get("remote_preferred")),
            )
            flash(msg, "success" if ok else "error")
            return redirect(url_for("profile.seeker_profile"))

        workspace = ctrl.get_seeker_workspace(uid)
        return render_template(
            "seeker/profile.html",
            profile=workspace["profile"],
            skills=workspace["skills"],
            profile_completion=ctrl.profile_completeness(
                workspace["profile"], workspace["skills"]
            ),
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
        )

    @role_required("seeker")
    def add_skill(self):
        ctrl = ProfileController(self._db())
        ok, msg = ctrl.add_skill(
            user_id=int(g.current_user["id"]),
            skill_name=request.form.get("skill_name", ""),
            level=request.form.get("level", "Intermediate"),
        )
        flash(msg, "success" if ok else "error")
        return redirect(url_for("profile.seeker_profile"))

    @role_required("seeker")
    def remove_skill(self, skill_id: int):
        ctrl = ProfileController(self._db())
        ok, msg = ctrl.remove_skill(int(g.current_user["id"]), skill_id)
        flash(msg, "success" if ok else "error")
        return redirect(url_for("profile.seeker_profile"))

    @role_required("seeker")
    def upload_cv(self):
        ctrl = ProfileController(self._db())
        ok, msg = ctrl.upload_cv(int(g.current_user["id"]), request.files.get("cv_file"))
        flash(msg, "success" if ok else "error")
        return redirect(url_for("profile.seeker_profile"))

    @role_required("seeker")
    def upload_photo(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])

        ok, msg, new_path = _save_profile_image(request.files.get("photo_file"), f"user{uid}")
        if not ok:
            flash(msg, "error")
            return redirect(url_for("profile.seeker_profile"))

        old = ctrl.profiles.get_candidate_profile(uid)
        old_path = old.get("photo_path") if old else None

        ctrl.profiles.update_photo_path(uid, new_path)
        _remove_old_image(old_path)

        flash("Profile photo updated.", "success")
        return redirect(url_for("profile.seeker_profile"))

    @login_required
    def download_cv(self, user_id: int):
        ctrl = ProfileController(self._db())
        full_path, download_name, err = ctrl.resolve_cv_download(g.current_user, user_id)
        if err or not full_path:
            status = 403 if err and "Forbidden" in err else 404
            return render_template("errors/403.html", message=err), status
        return send_file(str(full_path), as_attachment=True, download_name=download_name)

    @login_required
    def view_cv(self, user_id: int):
        ctrl = ProfileController(self._db())
        full_path, download_name, err = ctrl.resolve_cv_download(g.current_user, user_id)
        if err or not full_path:
            status = 403 if err and "Forbidden" in err else 404
            return render_template("errors/403.html", message=err), status
        return send_file(str(full_path), as_attachment=False, download_name=download_name)

    @role_required("employer")
    def employer_company(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        if request.method == "POST":
            ok, msg = ctrl.save_company_profile(
                owner_id=uid,
                name=request.form.get("name", ""),
                description=request.form.get("description", ""),
                location=request.form.get("location", "Kathmandu"),
                website=request.form.get("website", ""),
                industry=request.form.get("industry", ""),
                company_size=request.form.get("company_size", ""),
            )
            flash(msg, "success" if ok else "error")
            if ok:
                return redirect(url_for("jobs.employer_dashboard"))

        company = ctrl.profiles.get_company_by_owner(uid)
        return render_template(
            "employer/company.html",
            company=company,
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
            company_sizes=COMPANY_SIZE_OPTIONS,
        )

    @role_required("employer")
    def upload_logo(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])

        company = ctrl.profiles.get_company_by_owner(uid)
        if not company:
            flash("Save your company profile first, then upload a logo.", "warning")
            return redirect(url_for("profile.employer_company"))

        ok, msg, new_path = _save_profile_image(request.files.get("logo_file"), f"company{uid}")
        if not ok:
            flash(msg, "error")
            return redirect(url_for("profile.employer_company"))

        old_path = company.get("logo_path")
        ctrl.profiles.update_company_logo(uid, new_path)
        _remove_old_image(old_path)

        flash("Company logo updated.", "success")
        return redirect(url_for("profile.employer_company"))

    # --- JSON APIs ---

    @role_required("seeker")
    def api_seeker_profile(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
            ok, msg = ctrl.save_seeker_profile(
                user_id=uid,
                headline=payload.get("headline", ""),
                education=payload.get("education", "Bachelors"),
                experience_years=payload.get("experience_years", 0),
                location=payload.get("location", "Kathmandu"),
                job_types=payload.get("job_types") or [],
                min_salary_npr=payload.get("min_salary_npr", 0),
                remote_preferred=bool(payload.get("remote_preferred", False)),
            )
            workspace = ctrl.get_seeker_workspace(uid)
            return jsonify({"ok": ok, "message": msg, **workspace}), (200 if ok else 400)
        return jsonify(ctrl.get_seeker_workspace(uid))

    @role_required("seeker")
    def api_skills(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
            ok, msg = ctrl.add_skill(
                user_id=uid,
                skill_name=payload.get("skill_name", ""),
                level=payload.get("level", "Intermediate"),
            )
            return jsonify({"ok": ok, "message": msg, "skills": ctrl.profiles.get_candidate_skills(uid)}), (200 if ok else 400)
        return jsonify({"skills": ctrl.profiles.get_candidate_skills(uid)})

    @role_required("seeker")
    def api_delete_skill(self, skill_id: int):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        ok, msg = ctrl.remove_skill(uid, skill_id)
        return jsonify({"ok": ok, "message": msg, "skills": ctrl.profiles.get_candidate_skills(uid)}), (200 if ok else 404)

    @role_required("seeker")
    def api_upload_cv(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        ok, msg = ctrl.upload_cv(uid, request.files.get("cv_file"))
        profile = ctrl.profiles.get_candidate_profile(uid)
        return jsonify({
            "ok": ok,
            "message": msg,
            "cv_filename": profile.get("cv_filename") if profile else None,
            "download_url": url_for("profile.download_cv", user_id=uid) if ok else None,
        }), (200 if ok else 400)

    @role_required("employer")
    def api_employer_company(self):
        ctrl = ProfileController(self._db())
        uid = int(g.current_user["id"])
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
            ok, msg = ctrl.save_company_profile(
                owner_id=uid,
                name=payload.get("name", ""),
                description=payload.get("description", ""),
                location=payload.get("location", "Kathmandu"),
                website=payload.get("website", ""),
                industry=payload.get("industry", ""),
                company_size=payload.get("company_size", ""),
            )
            return jsonify({"ok": ok, "message": msg, "company": ctrl.profiles.get_company_by_owner(uid)}), (200 if ok else 400)
        return jsonify({"company": ctrl.profiles.get_company_by_owner(uid)})