"""OOP ProfileRouter Blueprint (Stories 7, 8, 9, 13 HTML & JSON APIs)."""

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
from app.controllers.profile_controller import ProfileController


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
        bp.add_url_rule("/cv/<int:user_id>", view_func=self.download_cv, methods=["GET"])
        bp.add_url_rule("/employer/company", view_func=self.employer_company, methods=["GET", "POST"])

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

    @login_required
    def download_cv(self, user_id: int):
        ctrl = ProfileController(self._db())
        full_path, download_name, err = ctrl.resolve_cv_download(g.current_user, user_id)
        if err or not full_path:
            status = 403 if err and "Forbidden" in err else 404
            return render_template("errors/403.html", message=err), status
        return send_file(str(full_path), as_attachment=True, download_name=download_name)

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
            )
            flash(msg, "success" if ok else "error")
            if ok:
                return redirect(url_for("jobs.employer_dashboard"))

        company = ctrl.profiles.get_company_by_owner(uid)
        return render_template(
            "employer/company.html",
            company=company,
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
        )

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
            )
            return jsonify({"ok": ok, "message": msg, "company": ctrl.profiles.get_company_by_owner(uid)}), (200 if ok else 400)
        return jsonify({"company": ctrl.profiles.get_company_by_owner(uid)})
