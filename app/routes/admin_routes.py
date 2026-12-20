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
