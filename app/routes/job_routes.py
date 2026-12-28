"""Job publishing, management, browsing, and filtering routes (Stories 10-12, 17-18)."""
from app.models.job_model import is_expired, today_nepal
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

from app.controllers.auth_controller import role_required
from app.controllers.job_controller import JobController
from app.matching.explain import evaluate_match
from app.matching.semantic import get_scorer
from app.matching.taxonomy import build_taxonomy_lookup
from app.models.application_model import ApplicationModel
from app.models.taxonomy_model import TaxonomyModel
from app.controllers.application_controller import ApplicationController
from app.controllers.job_report_controller import JobReportController
from app.models.job_report_model import JobReportModel, REPORT_REASONS



class JobRouter:
    """Encapsulates public job discovery and employer job management."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("jobs", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        bp.add_url_rule("/jobs", view_func=self.list_jobs, methods=["GET"])
        bp.add_url_rule("/jobs/<int:job_id>", view_func=self.job_detail, methods=["GET"])
        bp.add_url_rule(
            "/jobs/<int:job_id>/report",
            view_func=self.submit_job_report,
            methods=["POST"],
        )
        bp.add_url_rule("/seeker/saved", view_func=self.saved_jobs, methods=["GET"])
        bp.add_url_rule(
            "/seeker/saved/<int:job_id>/remove",
            view_func=self.toggle_save_job,
            methods=["POST"],
        )
        bp.add_url_rule("/employer/dashboard", view_func=self.employer_dashboard, methods=["GET"])
        bp.add_url_rule("/employer/jobs/new", view_func=self.create_job, methods=["GET", "POST"])
        bp.add_url_rule("/employer/jobs/<int:job_id>/edit", view_func=self.edit_job, methods=["GET", "POST"])
        bp.add_url_rule("/employer/jobs/<int:job_id>/status", view_func=self.change_status, methods=["POST"])
        bp.add_url_rule("/employer/jobs/<int:job_id>/delete", view_func=self.delete_job, methods=["POST"])

        bp.add_url_rule("/api/jobs", view_func=self.api_list_jobs, methods=["GET"])
        bp.add_url_rule("/api/jobs/<int:job_id>", view_func=self.api_job_detail, methods=["GET"])
        bp.add_url_rule("/api/employer/jobs", view_func=self.api_create_job, methods=["POST"])
        bp.add_url_rule(
            "/api/employer/jobs/<int:job_id>",
            view_func=self.api_update_or_delete_job,
            methods=["PUT", "DELETE"],
        )
        bp.add_url_rule(
            "/api/employer/jobs/<int:job_id>/status",
            view_func=self.api_change_status,
            methods=["PATCH", "POST"],
        )
        bp.add_url_rule(
            "/api/jobs/<int:job_id>/save",
            view_func=self.api_toggle_save,
            methods=["POST"],
        )
        bp.add_url_rule("/api/jobs/saved", view_func=self.api_saved_jobs, methods=["GET"])
        bp.add_url_rule("/api/seeker/saved", view_func=self.api_saved_jobs, methods=["GET"])
        bp.add_url_rule(
            "/api/employer/dashboard",
            view_func=self.api_employer_dashboard,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/admin/evaluation/taxonomy",
            view_func=self.import_skill_taxonomy,
            methods=["POST"],
        )

    def _browse_data(self):
        return JobController(self._db()).browse_jobs(
            q=request.args.get("q", ""),
            location=request.args.get("location", ""),
            job_type=request.args.get("type", ""),
            max_exp_raw=request.args.get("max_exp", ""),
            sort=request.args.get("sort", "newest"),
            page=request.args.get("page", 1),
        )

    
    
    def list_jobs(self):
        data = self._browse_data()

        match_scores = {}
        user = getattr(g, "current_user", None)

        if user and user.get("role") == "seeker":
            db = self._db()
            ctrl = JobController(db)

            user_id = int(user["id"])
            candidate = ctrl.profiles.get_candidate_profile(user_id)

            if candidate:
                candidate["skills"] = ctrl.profiles.get_candidate_skills(user_id)

                taxonomy_lookup = build_taxonomy_lookup(
                    TaxonomyModel(db).list_relations()
                )

                semantic_scorer = get_scorer()

                mode = request.args.get("mode", "hybrid")

                for job in data["jobs"]:
                    match_scores[job["id"]] = evaluate_match(
                        candidate,
                        job,
                        mode=mode,
                        taxonomy_lookup=taxonomy_lookup,
                        semantic_scorer=semantic_scorer,
                )

        return render_template(
            "jobs/list.html",
            jobs=data["jobs"],
            total=data["total"],
            filters=data["filters"],
            locations=current_app.config.get("ALLOWED_LOCATIONS", []),
            page=data["page"],
            total_pages=data["total_pages"],
            match_scores=match_scores,
        )



    def job_detail(self, job_id: int):
        db = self._db()
        ctrl = JobController(db)

        job = ctrl.jobs.get_job_by_id(job_id)

        if not job or job.get("status") != "open":
            return render_template("errors/404.html"), 404

        existing_app = None
        match = None
        mode = request.args.get("mode", "hybrid")

        user = getattr(g, "current_user", None)

        if user and user.get("role") == "seeker":
            user_id = int(user["id"])

            existing_app = ApplicationModel(db).find_by_job_and_user(
                job_id, user_id
            )   

            candidate = ctrl.profiles.get_candidate_profile(user_id)

            if candidate:
                candidate["skills"] = ctrl.profiles.get_candidate_skills(
                    user_id
                )

                match = evaluate_match(
                    candidate,
                    job,
                    mode=mode,
                    taxonomy_lookup=build_taxonomy_lookup(
                        TaxonomyModel(db).list_relations()
                    ),
                    semantic_scorer=get_scorer(),
                )

        is_saved = bool(user and user.get("role") == "seeker"
                        and job_id in ctrl.jobs.get_saved_job_ids(int(user["id"])))
        existing_report = None
        employer_user_id = job.get("employer_user_id")
        if employer_user_id is None:
            employer_user_id = job.get("employer_id")
        can_report_job = bool(
            user
            and user.get("role") == "seeker"
            and (
                employer_user_id is None
                or int(employer_user_id) != int(user["id"])
            )
        )
        if can_report_job:
            try:
                existing_report = JobReportModel(db).find_by_job_and_reporter(
                    job_id, int(user["id"])
                )
            except Exception:
                existing_report = None

        return render_template(
            "jobs/detail.html",
            is_saved=is_saved,
            job=job,
            
            expired=is_expired(job),
            existing_app=existing_app,
            match=match,
            mode=mode,
            existing_report=existing_report,
            can_report_job=can_report_job,
            report_reasons=REPORT_REASONS,
        )

    @role_required("seeker")
    def submit_job_report(self, job_id: int):
        ok, message, report_id = JobReportController(self._db()).submit(
            job_id,
            int(g.current_user["id"]),
            request.form.get("reason", ""),
            request.form.get("description", ""),
            request.form.get("evidence_url", ""),
        )
        flash(message, "success" if ok else "error")
        return redirect(url_for("jobs.job_detail", job_id=job_id))

    @role_required("seeker")
    def saved_jobs(self):
        jobs = JobController(self._db()).jobs.list_saved_jobs(int(g.current_user["id"]))
        return render_template("seeker/saved.html", jobs=jobs, match_scores={})

    @role_required("seeker")
    def toggle_save_job(self, job_id: int):
        jobs = JobController(self._db()).jobs
        user_id = int(g.current_user["id"])
        if job_id in set(jobs.get_saved_job_ids(user_id)):
            jobs.unsave_job(user_id, job_id)
        else:
            jobs.save_job(user_id, job_id)
        if request.form.get("next") == "detail":
            return redirect(url_for("jobs.job_detail", job_id=job_id))
        return redirect(url_for("jobs.saved_jobs"))

    @role_required("employer")
    def employer_dashboard(self):
        user_id = int(g.current_user["id"])

        ctrl = JobController(self._db())
        company = ctrl.profiles.get_company_by_owner(user_id)

        jobs = (
            ctrl.jobs.list_company_jobs(int(company["id"]))
            if company else []
        )

        application_ctrl = ApplicationController(self._db())
        stats = application_ctrl.get_employer_dashboard_summary(user_id)
        recent_applications = application_ctrl.apps.list_recent_company_applications(user_id)

        return render_template(
            "employer/dashboard.html",
            company=company,
            jobs=jobs,
            stats=stats,
            recent_applications=recent_applications,
            today=today_nepal(),
        )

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
        ok, msg = JobController(self._db()).change_job_status(
            int(g.current_user["id"]),
            job_id,
            request.form.get("status", "closed"),
        )
        flash(msg, "success" if ok else "error")
        return redirect(url_for("jobs.employer_dashboard"))

    @role_required("employer")
    def delete_job(self, job_id: int):
        ok, msg = JobController(self._db()).delete_job(int(g.current_user["id"]), job_id)
        flash(msg, "success" if ok else "error")
        return redirect(url_for("jobs.employer_dashboard"))

    def api_list_jobs(self):
        return jsonify(self._browse_data())

    def api_job_detail(self, job_id: int):
        job = JobController(self._db()).jobs.get_job_by_id(job_id)
        if not job or job.get("status") != "open":
            return jsonify({"error": "Job not found."}), 404
        return jsonify({"job": job})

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
            return jsonify({"ok": ok, "message": msg}), (200 if ok else 403)

        payload = request.get_json(silent=True) or {}
        ok, msg, _ = ctrl.create_or_update_job(uid, payload, job_id=job_id)
        if not ok:
            return jsonify({"ok": False, "error": msg}), (403 if "Forbidden" in msg else 400)
        return jsonify({"ok": True, "message": msg, "job": ctrl.jobs.get_job_by_id(job_id)})

    @role_required("employer")
    def api_change_status(self, job_id: int):
        payload = request.get_json(silent=True) or {}
        status = payload.get("status", "closed")
        ok, msg = JobController(self._db()).change_job_status(
            int(g.current_user["id"]),
            job_id,
            status,
        )
        return jsonify({"ok": ok, "message": msg, "status": status}), (200 if ok else 403)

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
        return jsonify({"stats": summary})

    @role_required("seeker")
    def api_match(self, job_id: int):
        ctrl = JobController(self._db())
        job = ctrl.jobs.get_job_by_id(job_id)
        if not job or job.get("status") != "open":
            return jsonify({"error": "Job not found."}), 404

        user_id = int(g.current_user["id"])
        candidate = ctrl.profiles.get_candidate_profile(user_id)
        if not candidate:
            return jsonify({"error": "Candidate profile not found."}), 404
        candidate["skills"] = ctrl.profiles.get_candidate_skills(user_id)
        result = evaluate_match(
            candidate,
            job,
            mode=request.args.get("mode", "rules"),
            taxonomy_lookup=build_taxonomy_lookup(
                TaxonomyModel(self._db()).list_relations()
            ),
            semantic_scorer=get_scorer(),
        )
        return jsonify(result)
    