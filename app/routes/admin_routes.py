from flask import g, jsonify, request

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