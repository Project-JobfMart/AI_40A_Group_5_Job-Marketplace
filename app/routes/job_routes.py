"""OOP JobRouter Blueprint (Stories 10-12, 17-20, 26 HTML & JSON APIs)."""

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.application_controller import ApplicationController
from app.controllers.auth_controller import role_required
from app.controllers.job_controller import JobController
from app.controllers.matching_controller import MatchingController
from app.models.application_model import ApplicationModel


class JobRouter:
    """Encapsulates job marketplace browsing, saving, and employer job CRUD routes."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("jobs", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        # HTML routes
        bp.add_url_rule("/jobs", view_func=self.list_jobs, methods=["GET"])
        bp.add_url_rule("/jobs/<int:job_id>", view_func=self.job_detail, methods=["GET"])
        bp.add_url_rule("/jobs/<int:job_id>/save", view_func=self.toggle_save_job, methods=["POST"])
        bp.add_url_rule("/seeker/saved", view_func=self.saved_jobs, methods=["GET"])
        bp.add_url_rule("/employer/dashboard", view_func=self.employer_dashboard, methods=["GET"])
        bp.add_url_rule("/employer/jobs/new", view_func=self.create_job, methods=["GET", "POST"])
        bp.add_url_rule("/employer/jobs/<int:job_id>/edit", view_func=self.edit_job, methods=["GET", "POST"])
        bp.add_url_rule("/employer/jobs/<int:job_id>/status", view_func=self.change_status, methods=["POST"])
        bp.add_url_rule("/employer/jobs/<int:job_id>/delete", view_func=self.delete_job, methods=["POST"])

        # JSON APIs (Stories 10-12, 17-20, 26)
        bp.add_url_rule("/api/jobs", view_func=self.api_list_jobs, methods=["GET"])
        bp.add_url_rule("/api/jobs/<int:job_id>", view_func=self.api_job_detail, methods=["GET"])
        bp.add_url_rule("/api/jobs/<int:job_id>/save", view_func=self.api_toggle_save, methods=["POST"])
        bp.add_url_rule("/api/seeker/saved", view_func=self.api_saved_jobs, methods=["GET"])
        bp.add_url_rule("/api/employer/dashboard", view_func=self.api_employer_dashboard, methods=["GET"])
        bp.add_url_rule("/api/employer/jobs", view_func=self.api_create_job, methods=["POST"])
        bp.add_url_rule("/api/employer/jobs/<int:job_id>", view_func=self.api_update_or_delete_job, methods=["PUT", "DELETE"])
        bp.add_url_rule("/api/employer/jobs/<int:job_id>/status", view_func=self.api_change_status, methods=["PATCH", "POST"])

    def list_jobs(self):
        ctrl = JobController(self._db())
        data = ctrl.browse_jobs(
            q=request.args.get("q", ""),
            location=request.args.get("location", ""),
            job_type=request.args.get("type", ""),
            max_exp_raw=request.args.get("max_exp", ""),
            sort=request.args.get("sort", "newest"),
            page_raw=request.args.get("page", "1"),
        )
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"

        match_scores = {}
        saved_ids = set()
        user = getattr(g, "current_user", None)
        if user and user.get("role") == "seeker":
            uid = int(user["id"])
            saved_ids = set(ctrl.jobs.get_saved_job_ids(uid))
            match_ctrl = MatchingController(self._db())
            match_scores = match_ctrl.score_jobs_for_seeker(uid, data["jobs"], mode=mode)

        return render_template(
            "jobs/list.html",
            jobs=data["jobs"],
            total=data["total"],
            page=data["page"],
            total_pages=data["total_pages"],
            filters=data["filters"],
            mode=mode,
            match_scores=match_scores,
            saved_ids=saved_ids,
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
        )

    def job_detail(self, job_id: int):
        db = self._db()
        ctrl = JobController(db)
        job = ctrl.jobs.get_job_by_id(job_id)
        if not job or job.get("status") == "removed":
            return render_template("errors/404.html"), 404

        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"

        match_result = None
        is_saved = False
        existing_app = None
        user = getattr(g, "current_user", None)
        if user and user.get("role") == "seeker":
            uid = int(user["id"])
            is_saved = job_id in set(ctrl.jobs.get_saved_job_ids(uid))
            existing_app = ApplicationModel(db).find_by_job_and_user(job_id, uid)
            match_result = MatchingController(db).score_seeker_against_job(uid, job_id, mode=mode)

        return render_template(
            "jobs/detail.html",
            job=job,
            mode=mode,
            match_result=match_result,
            is_saved=is_saved,
            existing_app=existing_app,
        )

    @role_required("seeker")
    def toggle_save_job(self, job_id: int):
        ctrl = JobController(self._db())
        uid = int(g.current_user["id"])
        saved = set(ctrl.jobs.get_saved_job_ids(uid))
        if job_id in saved:
            ctrl.jobs.unsave_job(uid, job_id)
            flash("Removed job from saved list.", "success")
        else:
            ctrl.jobs.save_job(uid, job_id)
            flash("Saved job for later.", "success")
        return redirect(request.referrer or url_for("jobs.job_detail", job_id=job_id))

    @role_required("seeker")
    def saved_jobs(self):
        ctrl = JobController(self._db())
        uid = int(g.current_user["id"])
        jobs = ctrl.jobs.list_saved_jobs(uid)
        match_scores = MatchingController(self._db()).score_jobs_for_seeker(uid, jobs, mode="hybrid")
        return render_template("seeker/saved.html", jobs=jobs, match_scores=match_scores)

    @role_required("employer")
    def employer_dashboard(self):
        summary = ApplicationController(self._db()).get_employer_dashboard_summary(
            int(g.current_user["id"])
        )
        return render_template("employer/dashboard.html", **summary)

    @role_required("employer")
    def create_job(self):
        ctrl = JobController(self._db())
        company = ctrl.profiles.get_company_by_owner(int(g.current_user["id"]))
        if not company:
            flash("Please set up your company profile before posting a job.", "warning")
            return redirect(url_for("profile.employer_company"))

        if request.method == "POST":
            ok, msg, new_id = ctrl.create_or_update_job(
                int(g.current_user["id"]),
                request.form.to_dict(),
            )
            flash(msg, "success" if ok else "error")
            if ok and new_id:
                return redirect(url_for("jobs.employer_dashboard"))

        return render_template(
            "employer/job_form.html",
            job=None,
            company=company,
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
        )

    @role_required("employer")
    def edit_job(self, job_id: int):
        ctrl = JobController(self._db())
        company = ctrl.profiles.get_company_by_owner(int(g.current_user["id"]))
        job = ctrl.jobs.get_job_by_id(job_id)
        if not company or not job or int(job["company_id"]) != int(company["id"]):
            return render_template("errors/403.html", message="You can only edit your own postings."), 403

        if request.method == "POST":
            ok, msg, _ = ctrl.create_or_update_job(
                int(g.current_user["id"]),
                request.form.to_dict(),
                job_id=job_id,
            )
            flash(msg, "success" if ok else "error")
            if ok:
                return redirect(url_for("jobs.employer_dashboard"))

        req_csv = ", ".join(s["name"] for s in job.get("skills", []) if s.get("required"))
        nice_csv = ", ".join(s["name"] for s in job.get("skills", []) if not s.get("required"))
        return render_template(
            "employer/job_form.html",
            job=job,
            req_csv=req_csv,
            nice_csv=nice_csv,
            company=company,
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
        )

    @role_required("employer")
    def change_status(self, job_id: int):
        ctrl = JobController(self._db())
        status = request.form.get("status", "closed")
        ok, msg = ctrl.change_job_status(int(g.current_user["id"]), job_id, status)
        flash(msg, "success" if ok else "error")
        return redirect(url_for("jobs.employer_dashboard"))

    @role_required("employer")
    def delete_job(self, job_id: int):
        ctrl = JobController(self._db())
        ok, msg = ctrl.delete_job(int(g.current_user["id"]), job_id)
        flash(msg, "success" if ok else "error")
        return redirect(url_for("jobs.employer_dashboard"))

    # --- JSON APIs ---

    def api_list_jobs(self):
        ctrl = JobController(self._db())
        data = ctrl.browse_jobs(
            q=request.args.get("q", ""),
            location=request.args.get("location", ""),
            job_type=request.args.get("type", ""),
            max_exp_raw=request.args.get("max_exp", ""),
            sort=request.args.get("sort", "newest"),
            page_raw=request.args.get("page", "1"),
        )
        return jsonify(data)

    def api_job_detail(self, job_id: int):
        ctrl = JobController(self._db())
        job = ctrl.jobs.get_job_by_id(job_id)
        if not job or job.get("status") == "removed":
            return jsonify({"error": "Job not found."}), 404
        return jsonify({"job": job})

    @role_required("seeker")
    def api_toggle_save(self, job_id: int):
        ctrl = JobController(self._db())
        uid = int(g.current_user["id"])
        saved = set(ctrl.jobs.get_saved_job_ids(uid))
        if job_id in saved:
            ctrl.jobs.unsave_job(uid, job_id)
            return jsonify({"ok": True, "saved": False, "job_id": job_id})
        ctrl.jobs.save_job(uid, job_id)
        return jsonify({"ok": True, "saved": True, "job_id": job_id})

    @role_required("seeker")
    def api_saved_jobs(self):
        ctrl = JobController(self._db())
        jobs = ctrl.jobs.list_saved_jobs(int(g.current_user["id"]))
        return jsonify({"jobs": jobs})

    @role_required("employer")
    def api_employer_dashboard(self):
        summary = ApplicationController(self._db()).get_employer_dashboard_summary(
            int(g.current_user["id"])
        )
        return jsonify(summary)

    @role_required("employer")
    def api_create_job(self):
        ctrl = JobController(self._db())
        payload = request.get_json(silent=True) or {}
        ok, msg, new_id = ctrl.create_or_update_job(int(g.current_user["id"]), payload)
        if not ok:
            return jsonify({"ok": False, "error": msg}), 400
        return jsonify({"ok": True, "message": msg, "job_id": new_id, "job": ctrl.jobs.get_job_by_id(new_id)}), 201

    @role_required("employer")
    def api_update_or_delete_job(self, job_id: int):
        ctrl = JobController(self._db())
        uid = int(g.current_user["id"])
        if request.method == "DELETE":
            ok, msg = ctrl.delete_job(uid, job_id)
            status = 200 if ok else 403
            return jsonify({"ok": ok, "message": msg}), status
        payload = request.get_json(silent=True) or {}
        ok, msg, _ = ctrl.create_or_update_job(uid, payload, job_id=job_id)
        if not ok:
            status = 403 if "Forbidden" in msg else 400
            return jsonify({"ok": False, "error": msg}), status
        return jsonify({"ok": True, "message": msg, "job": ctrl.jobs.get_job_by_id(job_id)})

    @role_required("employer")
    def api_change_status(self, job_id: int):
        ctrl = JobController(self._db())
        payload = request.get_json(silent=True) or {}
        status = payload.get("status", "closed")
        ok, msg = ctrl.change_job_status(int(g.current_user["id"]), job_id, status)
        code = 200 if ok else 403
        return jsonify({"ok": ok, "message": msg, "status": status}), code
