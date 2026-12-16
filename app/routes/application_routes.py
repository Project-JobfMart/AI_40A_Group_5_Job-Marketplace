"""OOP ApplicationRouter Blueprint (Stories 14, 15, 16, 22, 27 HTML & JSON APIs)."""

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
from app.controllers.auth_controller import login_required, role_required
from app.controllers.matching_controller import MatchingController
from app.models.application_model import VALID_STATUSES


class ApplicationRouter:
    """Encapsulates job applications, status tracking, notifications, and applicant views."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("applications", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        # HTML routes
        bp.add_url_rule("/jobs/<int:job_id>/apply", view_func=self.apply, methods=["POST"])
        bp.add_url_rule("/seeker/applications", view_func=self.seeker_applications, methods=["GET"])
        bp.add_url_rule("/seeker/notifications", view_func=self.notifications, methods=["GET"])
        bp.add_url_rule("/notifications/<int:notif_id>/read", view_func=self.mark_read, methods=["POST"])
        bp.add_url_rule("/notifications/read-all", view_func=self.mark_all_read, methods=["POST"])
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

        # JSON APIs (Stories 14, 15, 16, 22)
        bp.add_url_rule("/api/jobs/<int:job_id>/apply", view_func=self.api_apply, methods=["POST"])
        bp.add_url_rule("/api/seeker/applications", view_func=self.api_seeker_applications, methods=["GET"])
        bp.add_url_rule("/api/notifications", view_func=self.api_notifications, methods=["GET"])
        bp.add_url_rule("/api/notifications/<int:notif_id>/read", view_func=self.api_mark_read, methods=["POST"])
        bp.add_url_rule("/api/notifications/read-all", view_func=self.api_mark_all_read, methods=["POST"])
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

    @login_required
    def notifications(self):
        ctrl = ApplicationController(self._db())
        items = ctrl.apps.list_notifications(int(g.current_user["id"]))
        return render_template("seeker/notifications.html", notifications=items)

    @login_required
    def mark_read(self, notif_id: int):
        ctrl = ApplicationController(self._db())
        ctrl.apps.mark_notification_read(notif_id, int(g.current_user["id"]))
        return redirect(url_for("applications.notifications"))

    @login_required
    def mark_all_read(self):
        ctrl = ApplicationController(self._db())
        ctrl.apps.mark_all_notifications_read(int(g.current_user["id"]))
        flash("All notifications marked as read.", "success")
        return redirect(url_for("applications.notifications"))

    @role_required("employer")
    def employer_applicants(self, job_id: int):
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"

        match_ctrl = MatchingController(self._db())
        job, ranked_applicants, err = match_ctrl.rank_applicants_for_job(
            employer_user_id=int(g.current_user["id"]),
            job_id=job_id,
            mode=mode,
        )
        if err:
            return render_template("errors/403.html", message=err), 403
        return render_template(
            "employer/applicants.html",
            job=job,
            applicants=ranked_applicants,
            mode=mode,
            statuses=VALID_STATUSES,
        )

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

    @login_required
    def api_notifications(self):
        ctrl = ApplicationController(self._db())
        items = ctrl.apps.list_notifications(int(g.current_user["id"]))
        unread = sum(1 for item in items if not item.get("is_read"))
        return jsonify({"notifications": items, "unread_count": unread})

    @login_required
    def api_mark_read(self, notif_id: int):
        ctrl = ApplicationController(self._db())
        uid = int(g.current_user["id"])
        affected = ctrl.apps.mark_notification_read(notif_id, uid)
        items = ctrl.apps.list_notifications(uid)
        unread = sum(1 for item in items if not item.get("is_read"))
        return jsonify({"ok": affected > 0, "unread_count": unread})

    @login_required
    def api_mark_all_read(self):
        ctrl = ApplicationController(self._db())
        ctrl.apps.mark_all_notifications_read(int(g.current_user["id"]))
        return jsonify({"ok": True, "unread_count": 0})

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
