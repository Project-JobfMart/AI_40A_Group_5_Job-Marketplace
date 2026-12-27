"""OOP ApplicationRouter Blueprint for Stories 14-16."""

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
from app.controllers.matching_controller import MatchingController
from app.models.application_model import VALID_STATUSES


class ApplicationRouter:
    """Encapsulates applications, status tracking, and applicant views."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("applications", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        bp.add_url_rule("/jobs/<int:job_id>/apply", view_func=self.apply, methods=["POST"])
        bp.add_url_rule("/seeker/applications", view_func=self.seeker_applications, methods=["GET"])
        bp.add_url_rule(
            "/seeker/notifications",
            view_func=self.seeker_notifications,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/seeker/notifications/<int:notif_id>/read",
            view_func=self.mark_read,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/seeker/notifications/read-all",
            view_func=self.mark_all_read,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/employer/notifications",
            view_func=self.employer_notifications,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/employer/notifications/<int:notif_id>/read",
            endpoint="employer_mark_read",
            view_func=self.mark_read,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/employer/notifications/read-all",
            endpoint="employer_mark_all_read",
            view_func=self.mark_all_read,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/employer/jobs/<int:job_id>/applicants",
            view_func=self.employer_applicants,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/employer/applications/<int:app_id>/status",
            view_func=self.update_status,
            methods=["POST"],
        )

        bp.add_url_rule("/api/jobs/<int:job_id>/apply", view_func=self.api_apply, methods=["POST"])
        bp.add_url_rule("/api/seeker/applications", view_func=self.api_seeker_applications, methods=["GET"])
        bp.add_url_rule(
            "/api/employer/jobs/<int:job_id>/applicants",
            view_func=self.api_employer_applicants,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/api/employer/applications/<int:app_id>/status",
            view_func=self.api_update_status,
            methods=["POST"],
        )

        bp.add_url_rule(
            "/employer/applications/<int:app_id>/schedule-interview",
            view_func=self.schedule_interview,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/employer/applicants",
            endpoint="employer_applicants_overview",
            view_func=self.employer_applicants_overview,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/api/employer/applicants/<status>",
            endpoint="employer_applicants_by_status",
            view_func=self.employer_applicants_by_status,
            methods=["GET"],
        )
        
        bp.add_url_rule("/api/notifications", view_func=self.api_notifications, methods=["GET"])
        bp.add_url_rule(
            "/api/notifications/<int:notif_id>/read",
            view_func=self.api_mark_read,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/api/notifications/read-all",
            view_func=self.api_mark_all_read,
            methods=["POST"],
        )

        bp.add_url_rule(
            "/seeker/applications/<int:app_id>/withdraw",
            view_func=self.withdraw,
            methods=["POST"],
        )

    @role_required("seeker")
    def apply(self, job_id: int):
        ctrl = ApplicationController(self._db())
        ok, msg, _ = ctrl.apply_to_job(
            user_id=int(g.current_user["id"]),
            job_id=job_id,
            cover_note=request.form.get("cover_note", ""),
        )
        flash(msg, "success" if ok else "error")
        return redirect(url_for("jobs.job_detail", job_id=job_id))

    @role_required("seeker")
    def seeker_applications(self):
        ctrl = ApplicationController(self._db())
        apps = ctrl.apps.list_seeker_applications(int(g.current_user["id"]))
        return render_template(
            "seeker/applications.html",
            applications=apps,
            pipeline_stages=VALID_STATUSES[:-1],
        )

    @role_required("seeker")
    def withdraw(self, app_id: int):
        ok, msg = ApplicationController(self._db()).withdraw_application(
            int(g.current_user["id"]), app_id
        )
        flash(msg, "success" if ok else "error")
        return redirect(url_for("applications.seeker_applications"))

    @role_required("employer")
    def employer_applicants(self, job_id: int):
        job, applicants, err = ApplicationController(self._db()).get_employer_applicants(
            employer_user_id=int(g.current_user["id"]),
            job_id=job_id,
        )
        if err:
            return render_template("errors/403.html", message=err), 403
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"
        _, ranked, _ = MatchingController(self._db()).rank_applicants_for_job(
            int(g.current_user["id"]), job_id, mode=mode)
        by_id = {int(item["id"]): item for item in applicants}
        ordered = []
        for row in ranked:
            item = by_id[int(row.get("application_id", row.get("id")))]
            item["match"] = row["match"]
            ordered.append(item)

        return render_template(
            "employer/applicants.html",
            mode=mode,
            job=job,
            applicants=ordered,
            statuses=VALID_STATUSES,
        )
    
    @role_required("employer")
    def employer_applicants_overview(self):
        ctrl = ApplicationController(self._db())

        company = ctrl.profiles.get_company_by_owner(
            int(g.current_user["id"])
        )

        if not company:
            flash("Please complete your company profile first.", "warning")
            return redirect(url_for("profile.employer_company"))

        jobs = ctrl.jobs.list_company_jobs(int(company["id"]))

        if not jobs:
            flash("Please publish a job before viewing applicants.", "warning")
            return redirect(url_for("jobs.create_job"))

        target = jobs[0]

        for job in jobs:
            if job.get("applicant_count", 0) > 0:
                target = job
                break

        return redirect(
            url_for("applications.employer_applicants", job_id=target["id"])
        )

    @role_required("employer")
    def employer_applicants_by_status(self, status):
        rows = ApplicationController(self._db()).list_applicants_by_status(
            int(g.current_user["id"]), status
        )
        return jsonify(rows)


    @role_required("employer")
    def update_status(self, app_id: int):
        ctrl = ApplicationController(self._db())
        ok, msg, job_id = ctrl.update_application_status(
            employer_user_id=int(g.current_user["id"]),
            app_id=app_id,
            new_status=request.form.get("status", "Under Review"),
        )
        flash(msg, "success" if ok else "error")
        if job_id:
            return redirect(url_for("applications.employer_applicants", job_id=job_id))
        return redirect(url_for("jobs.employer_dashboard"))

    # --- JSON APIs ---

    @role_required("seeker")
    def api_apply(self, job_id: int):
        ctrl = ApplicationController(self._db())
        payload = request.get_json(silent=True) or {}
        ok, msg, app_id = ctrl.apply_to_job(
            user_id=int(g.current_user["id"]),
            job_id=job_id,
            cover_note=payload.get("cover_note", ""),
        )
        return jsonify({"ok": ok, "message": msg, "application_id": app_id}), (201 if ok else 400)

    @role_required("seeker")
    def api_seeker_applications(self):
        ctrl = ApplicationController(self._db())
        apps = ctrl.apps.list_seeker_applications(int(g.current_user["id"]))
        return jsonify({"applications": apps})

    @role_required("employer")
    def api_employer_applicants(self, job_id: int):
        ctrl = ApplicationController(self._db())
        job, applicants, err = ctrl.get_employer_applicants(int(g.current_user["id"]), job_id)
        if err:
            return jsonify({"error": err}), 403
        return jsonify({"job": job, "applicants": applicants})

    @role_required("employer")
    def api_update_status(self, app_id: int):
        ctrl = ApplicationController(self._db())
        payload = request.get_json(silent=True) or {}
        ok, msg, job_id = ctrl.update_application_status(
            employer_user_id=int(g.current_user["id"]),
            app_id=app_id,
            new_status=payload.get("status", ""),
        )
        code = 200 if ok else (403 if "Forbidden" in msg else 400)
        return jsonify({"ok": ok, "message": msg, "job_id": job_id, "status": payload.get("status", "")}), code

    
    @role_required("employer")
    def schedule_interview(self, app_id: int):
        ctrl = ApplicationController(self._db())

        ok, msg, job_id = ctrl.schedule_interview(
            employer_user_id=int(g.current_user["id"]),
            app_id=app_id,
            interview_date=request.form.get("interview_date", ""),
            interview_time=request.form.get("interview_time", ""),
            interview_type=request.form.get("interview_type", ""),
            interview_location=request.form.get("interview_location", ""),
            meeting_link=request.form.get("meeting_link", ""),
            interview_instructions=request.form.get("interview_instructions", ""),
        )

        flash(msg, "success" if ok else "error")

        if job_id:
            return redirect(
                url_for("applications.employer_applicants", job_id=job_id)
            )

        return redirect(url_for("jobs.employer_dashboard"))


    @role_required("seeker", "employer")
    def api_notifications(self):
        ctrl = ApplicationController(self._db())
        items = ctrl.apps.list_notifications(int(g.current_user["id"]))
        unread = sum(1 for item in items if not item.get("is_read"))
        return jsonify({"notifications": items, "unread_count": unread})

    @role_required("seeker", "employer")
    def api_mark_read(self, notif_id: int):
        ctrl = ApplicationController(self._db())
        uid = int(g.current_user["id"])
        affected = ctrl.apps.mark_notification_read(notif_id, uid)
        items = ctrl.apps.list_notifications(uid)
        unread = sum(1 for item in items if not item.get("is_read"))
        return jsonify({"ok": affected > 0, "unread_count": unread})

    @role_required("seeker", "employer")
    def api_mark_all_read(self):
        ctrl = ApplicationController(self._db())
        ctrl.apps.mark_all_notifications_read(int(g.current_user["id"]))
        return jsonify({"ok": True, "unread_count": 0})

    @role_required("seeker")
    def seeker_notifications(self):
        notifications = ApplicationController(self._db()).apps.list_notifications(
            int(g.current_user["id"])
        )
        return render_template("seeker/notification.html", notifications=notifications)

    @role_required("employer")
    def employer_notifications(self):
        notifications = ApplicationController(self._db()).apps.list_notifications(
            int(g.current_user["id"])
        )
        return render_template("seeker/notification.html", notifications=notifications)

    @role_required("seeker", "employer")
    def mark_read(self, notif_id: int):
        ApplicationController(self._db()).apps.mark_notification_read(
            notif_id,
            int(g.current_user["id"]),
        )
        endpoint = (
            "applications.employer_notifications"
            if g.current_user["role"] == "employer"
            else "applications.seeker_notifications"
        )
        return redirect(url_for(endpoint))

    @role_required("seeker", "employer")
    def mark_all_read(self):
        ApplicationController(self._db()).apps.mark_all_notifications_read(
            int(g.current_user["id"])
        )
        endpoint = (
            "applications.employer_notifications"
            if g.current_user["role"] == "employer"
            else "applications.seeker_notifications"
        )
        return redirect(url_for(endpoint))
