"""OOP AdminRouter Blueprint (Stories 29, 30 HTML & JSON APIs)."""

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

from app.controllers.admin_controller import AdminController
from app.controllers.auth_controller import role_required


class AdminRouter:
    """Encapsulates administrator user management, job moderation, and audit logs."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("admin", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        # HTML routes
        bp.add_url_rule("/admin/users", view_func=self.users, methods=["GET"])
        bp.add_url_rule("/admin/users/<int:user_id>/toggle", view_func=self.toggle_user, methods=["POST"])
        bp.add_url_rule("/admin/moderation", view_func=self.moderation, methods=["GET"])
        bp.add_url_rule("/admin/jobs/<int:job_id>/moderate", view_func=self.moderate_job, methods=["POST"])

        # JSON APIs (Stories 29, 30)
        bp.add_url_rule("/api/admin/users", view_func=self.api_users, methods=["GET"])
        bp.add_url_rule("/api/admin/users/<int:user_id>/toggle", view_func=self.api_toggle_user, methods=["POST"])
        bp.add_url_rule("/api/admin/moderation", view_func=self.api_moderation, methods=["GET"])
        bp.add_url_rule("/api/admin/jobs/<int:job_id>/moderate", view_func=self.api_moderate_job, methods=["POST"])

    @role_required("admin")
    def users(self):
        ctrl = AdminController(self._db())
        q = request.args.get("q", "")
        role = request.args.get("role", "")
        active = request.args.get("active", "")
        users_list = ctrl.admin.search_users(q=q, role=role, active_filter=active)
        stats = ctrl.admin.get_platform_stats()
        return render_template(
            "admin/users.html",
            users=users_list,
            stats=stats,
            filters={"q": q, "role": role, "active": active},
        )

    @role_required("admin")
    def toggle_user(self, user_id: int):
        ctrl = AdminController(self._db())
        want_active = request.form.get("active", "0") == "1"
        ok, msg = ctrl.toggle_user_active(int(g.current_user["id"]), user_id, want_active)
        flash(msg, "success" if ok else "error")
        return redirect(url_for("admin.users"))

    @role_required("admin")
    def moderation(self):
        ctrl = AdminController(self._db())
        q = request.args.get("q", "")
        status = request.args.get("status", "")
        jobs_list = ctrl.admin.list_jobs_for_moderation(q=q, status=status)
        logs = ctrl.admin.list_audit_logs(limit=100)
        return render_template(
            "admin/moderation_logs.html",
            jobs=jobs_list,
            logs=logs,
            filters={"q": q, "status": status},
        )

    @role_required("admin")
    def moderate_job(self, job_id: int):
        ctrl = AdminController(self._db())
        new_status = request.form.get("status", "removed")
        reason = request.form.get("reason", "")
        ok, msg = ctrl.moderate_job(int(g.current_user["id"]), job_id, new_status, reason)
        flash(msg, "success" if ok else "error")
        return redirect(url_for("admin.moderation"))

    # --- JSON APIs ---

    @role_required("admin")
    def api_users(self):
        ctrl = AdminController(self._db())
        users_list = ctrl.admin.search_users(
            q=request.args.get("q", ""),
            role=request.args.get("role", ""),
            active_filter=request.args.get("active", ""),
        )
        safe_users = [
            {k: v for k, v in u.items() if k != "password_hash"}
            for u in users_list
        ]
        return jsonify({"users": safe_users, "stats": ctrl.admin.get_platform_stats()})

    @role_required("admin")
    def api_toggle_user(self, user_id: int):
        ctrl = AdminController(self._db())
        payload = request.get_json(silent=True) or {}
        want_active = bool(payload.get("active", False))
        ok, msg = ctrl.toggle_user_active(int(g.current_user["id"]), user_id, want_active)
        return jsonify({"ok": ok, "message": msg, "active": want_active}), (200 if ok else 400)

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
