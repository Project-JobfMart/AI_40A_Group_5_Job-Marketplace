from flask import g, jsonify, request

"""Admin routes: dashboard and password."""

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.admin_controller import AdminController
from app.controllers.auth_controller import role_required


class AdminRoutes:
    def __init__(self, db):
        self._db = db

    @role_required("admin")
    def api_moderation(self):
        ctrl = AdminController(self._db())
        jobs_list = ctrl.admin.list_jobs_for_moderation(
            q=request.args.get("q", ""),
            status=request.args.get("status", ""),
        )
        logs = ctrl.admin.list_audit_logs(limit=100)
        return jsonify({"jobs": jobs_list, "audit_logs": logs})

    @role_required("admin")
    def api_moderate_job(self, job_id: int):
        ctrl = AdminController(self._db())
        payload = request.get_json(silent=True) or {}
        new_status = payload.get("status", "removed")
        reason = payload.get("reason", "")
        ok, msg = ctrl.moderate_job(int(g.current_user["id"]), job_id, new_status, reason)
        return jsonify({"ok": ok, "message": msg, "status": new_status}), (200 if ok else 400)
class AdminRouter:

    def __init__(self) -> None:
        self.blueprint = Blueprint(
            "admin",
            __name__,
            url_prefix="/admin",
        )
        self._register_routes()

    def _ctrl(self) -> AdminController:
        return AdminController(current_app.extensions["db"])

    @staticmethod
    def _actor():
        return g.current_user

    # ---------- Route registration ----------

    def _register_routes(self) -> None:
        bp = self.blueprint

        bp.add_url_rule(
            "",
            view_func=self.index,
            methods=["GET"],
        )

        bp.add_url_rule(
            "/dashboard",
            view_func=self.dashboard,
            methods=["GET"],
        )

        bp.add_url_rule(
            "/password",
            view_func=self.password,
            methods=["GET", "POST"],
        )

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
