"""Admin routes: dashboard and password."""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.admin_controller import AdminController
from app.controllers.alert_controller import AlertController
from app.controllers.auth_controller import role_required
from app.controllers.job_report_controller import JobReportController


class AdminRouter:

    def __init__(self) -> None:
        self.blueprint = Blueprint(
            "admin",
            __name__,
        )
        self._register_routes()

    def _ctrl(self) -> AdminController:
        return AdminController(current_app.extensions["db"])

    def _alerts(self) -> AlertController:
        return AlertController(current_app.extensions["db"])

    def _reports(self) -> JobReportController:
        return JobReportController(current_app.extensions["db"])

    @staticmethod
    def _actor():
        return g.current_user

    # ---------- Route registration ----------

    def _register_routes(self) -> None:
        bp = self.blueprint

        bp.add_url_rule("/admin/users", view_func=self.users, methods=["GET"])
        bp.add_url_rule("/admin/users/<int:user_id>/toggle", endpoint="toggle_user",
                        view_func=self.toggle_user_form, methods=["POST"])
        bp.add_url_rule("/admin/moderation", view_func=self.moderation, methods=["GET"])
        bp.add_url_rule("/admin/jobs/<int:job_id>/moderate", endpoint="moderate_job",
                        view_func=self.moderate_job_form, methods=["POST"])

        bp.add_url_rule(
            "/admin",
            view_func=self.index,
            methods=["GET"],
        )

        bp.add_url_rule(
            "/admin/dashboard",
            view_func=self.dashboard,
            methods=["GET"],
        )

        bp.add_url_rule(
            "/admin/password",
            view_func=self.password,
            methods=["GET", "POST"],
        )
        bp.add_url_rule(
            "/api/admin/users",
            view_func=self.api_users,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/api/admin/users/<int:user_id>/toggle",
            view_func=self.api_toggle_user,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/api/admin/moderation",
            view_func=self.api_moderation,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/api/admin/jobs/<int:job_id>/moderate",
            view_func=self.api_moderate_job,
            methods=["POST"],
        )
        bp.add_url_rule("/admin/companies/<int:company_id>/verify", view_func=self.verify_company,
                        methods=["POST"])
        bp.add_url_rule(
            "/admin/reports",
            view_func=self.reports,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/admin/reports/<int:report_id>",
            view_func=self.report_detail,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/admin/reports/<int:report_id>/status",
            view_func=self.update_report_status,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/admin/reports/<int:report_id>/remove-job",
            view_func=self.remove_reported_job,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/admin/reports/<int:report_id>/deactivate-employer",
            view_func=self.deactivate_report_employer,
            methods=["POST"],
        )

        for rule, view, method in (
            ("/admin/alerts", self.alerts, "GET"),
            ("/admin/alerts/unread-count", self.alerts_unread_count, "GET"),
            ("/admin/alerts/<int:alert_id>", self.alert_detail, "GET"),
            ("/admin/alerts/<int:alert_id>/open", self.open_alert, "POST"),
            ("/admin/alerts/<int:alert_id>/read", self.read_alert, "POST"),
            ("/admin/alerts/<int:alert_id>/delete", self.delete_alert, "POST"),
            ("/admin/alerts/read-all", self.read_all_alerts, "POST"),
            ("/admin/alerts/clear-read", self.clear_read_alerts, "POST"),
        ):
            bp.add_url_rule(rule, view_func=view, methods=[method])

    # ---------- Alerts ----------

    def _back_to_alerts(self, result):
        """Flash the result and return to the list, keeping the active filters."""
        ok, msg = result
        flash(msg, "success" if ok else "error")
        filters = AlertController.clean_filters(request.form)
        return redirect(url_for("admin.alerts",
                                **{k: v for k, v in filters.items() if v}))

    @role_required("admin")
    def alerts(self):
        return render_template("admin/alerts.html", admin_active="alerts",
                               **self._alerts().page_data(request.args))

    @role_required("admin")
    def alerts_unread_count(self):
        response = jsonify({"unread": self._alerts().unread_count()})
        response.headers["Cache-Control"] = "no-store"
        return response

    @role_required("admin")
    def alert_detail(self, alert_id: int):
        alert = self._alerts().get(alert_id)
        if not alert:
            abort(404)
        return render_template("admin/alert_detail.html",
                               admin_active="alerts", alert=alert)

    @role_required("admin")
    def open_alert(self, alert_id: int):
        if not self._alerts().open(alert_id):
            abort(404)
        return redirect(url_for("admin.alert_detail", alert_id=alert_id))

    @role_required("admin")
    def read_alert(self, alert_id: int):
        return self._back_to_alerts(self._alerts().mark_read(alert_id))

    @role_required("admin")
    def delete_alert(self, alert_id: int):
        return self._back_to_alerts(self._alerts().delete(alert_id))

    @role_required("admin")
    def read_all_alerts(self):
        return self._back_to_alerts(self._alerts().mark_all_read())

    @role_required("admin")
    def clear_read_alerts(self):
        return self._back_to_alerts(self._alerts().clear_read())

    @role_required("admin")
    def reports(self):
        return render_template(
            "admin/reports.html",
            admin_active="reports",
            **self._reports().page_data(request.args),
        )

    @role_required("admin")
    def report_detail(self, report_id: int):
        report = self._reports().detail(report_id)
        if not report:
            abort(404)
        return render_template(
            "admin/report_detail.html",
            admin_active="reports",
            report=report,
        )

    @role_required("admin")
    def update_report_status(self, report_id: int):
        ok, message = self._reports().update_status(
            report_id,
            int(g.current_user["id"]),
            request.form.get("status", ""),
            request.form.get("admin_notes", ""),
        )
        flash(message, "success" if ok else "error")
        return redirect(url_for("admin.report_detail", report_id=report_id))

    @role_required("admin")
    def remove_reported_job(self, report_id: int):
        ok, message = self._reports().remove_reported_job(
            report_id,
            int(g.current_user["id"]),
            request.form.get("admin_notes", ""),
        )
        flash(message, "success" if ok else "error")
        return redirect(url_for("admin.report_detail", report_id=report_id))

    @role_required("admin")
    def deactivate_report_employer(self, report_id: int):
        ok, message = self._reports().deactivate_employer(
            report_id,
            int(g.current_user["id"]),
            request.form.get("admin_notes", ""),
        )
        flash(message, "success" if ok else "error")
        return redirect(url_for("admin.report_detail", report_id=report_id))

    @role_required("admin")
    def api_users(self):
        users = self._ctrl().search_users(request.args.get("q", ""))
        return jsonify({"users": users})

    @role_required("admin")
    def api_toggle_user(self, user_id: int):
        payload = request.get_json(silent=True) or {}
        ok, msg = self._ctrl().toggle_user(
            int(g.current_user["id"]),
            user_id,
            bool(payload.get("active", True)),
        )
        return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)

    @role_required("admin")
    def users(self):
        ctrl = self._ctrl()
        filters = {k: request.args.get(k, "") for k in ("q", "role", "active")}
        data = ctrl.admin.dashboard_stats()
        stats = {
            "users_count": data["registered_users"],
            "open_jobs_count": data["open_jobs"],
            "applications_count": data["applications"],
            "eval_pairs_count": ctrl.admin.eval_pair_count(),
        }
        return render_template("admin/users.html", stats=stats, filters=filters,
                               users=ctrl.admin.list_users(**filters))

    @role_required("admin")
    def toggle_user_form(self, user_id: int):
        ok, msg = self._ctrl().toggle_user(
            int(g.current_user["id"]), user_id, request.form.get("active") == "1")
        flash(msg, "success" if ok else "error")
        return redirect(url_for("admin.users"))

    @role_required("admin")
    def moderation(self):
        ctrl = self._ctrl()
        filters = {k: request.args.get(k, "") for k in ("q", "status")}
        return render_template("admin/moderation_logs.html", filters=filters,
                               jobs=ctrl.admin.list_jobs_for_moderation(**filters),
                                logs=ctrl.admin.list_audit_logs(),
                               companies=ctrl.admin.list_companies())

    @role_required("admin")
    def moderate_job_form(self, job_id: int):
        ok, msg = self._ctrl().moderate_job(
            int(g.current_user["id"]), job_id,
            request.form.get("status", "removed"), request.form.get("reason", ""))
        flash(msg, "success" if ok else "error")
        return redirect(url_for("admin.moderation"))

    @role_required("admin")
    def verify_company(self, company_id: int):
        ok, msg = self._ctrl().set_company_verified(
            int(g.current_user["id"]), company_id, request.form.get("verified") == "1")
        flash(msg, "success" if ok else "error")
        return redirect(url_for("admin.moderation"))

    @role_required("admin")
    def api_moderation(self):
        ctrl = self._ctrl()
        if hasattr(ctrl.db, "jobs"):  # in-memory test database
            return jsonify({"jobs": list(ctrl.db.jobs),
                            "audit_logs": getattr(ctrl.db, "audit_logs", [])})
        return jsonify({
            "jobs": ctrl.admin.list_jobs_for_moderation(
                request.args.get("q", ""), request.args.get("status", "")),
            "audit_logs": ctrl.admin.list_audit_logs(),
        })

    @role_required("admin")
    def api_moderate_job(self, job_id: int):
        payload = request.get_json(silent=True) or {}
        ok, msg = self._ctrl().moderate_job(
            int(g.current_user["id"]),
            job_id,
            payload.get("status", "removed"),
            payload.get("reason", ""),
        )
        return jsonify({"ok": ok, "message": msg, "status": payload.get("status", "removed")}), (200 if ok else 400)

    # ---------- Dashboard ----------

    @role_required("admin")
    def index(self):
        return redirect(url_for("admin.dashboard"))

    @role_required("admin")
    def dashboard(self):
        data = self._ctrl().dashboard_data()

        return render_template(
            "admin/dashboard.html",
            admin_active="dashboard",
            **data,
        )

    # ---------- Change Password ----------

    @role_required("admin")
    def password(self):

        if request.method == "POST":
            ok, msg = self._ctrl().change_password(
                self._actor(),
                request.form.get("current_password", ""),
                request.form.get("new_password", ""),
                request.form.get("confirm_password", ""),
            )

            flash(msg, "success" if ok else "error")

            if ok:
                return redirect(url_for("admin.password"))

        return render_template(
            "admin/change_password.html",
            admin_active="password",
        )