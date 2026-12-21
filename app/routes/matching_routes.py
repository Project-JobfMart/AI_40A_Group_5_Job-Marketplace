    def api_import_taxonomy(self):
        payload = request.get_json(silent=True) or {}
        csv_text = payload.get("csv_text", "")
        ctrl = MatchingController(self._db())
        ok, msg, errors = ctrl.import_taxonomy_csv(int(g.current_user["id"]), csv_text)
        return jsonify({"ok": ok, "message": msg, "warnings": errors}), (200 if ok else 400)

    @role_required("admin")
    def import_pairs(self):
        file_obj = request.files.get("pairs_csv")
        csv_text = ""
        if file_obj and file_obj.filename:
            csv_text = file_obj.read().decode("utf-8", errors="replace")
        else:
            csv_text = request.form.get("pairs_text", "")

        ctrl = MatchingController(self._db())
        ok, msg, errors = ctrl.import_evaluation_pairs_csv(int(g.current_user["id"]), csv_text)
        flash(msg, "success" if ok else "error")
        if errors:
            flash(f"{len(errors)} row warning(s): {errors[0]}", "warning")
        return redirect(url_for("matching.admin_evaluation"))

    @role_required("admin")
    def api_import_pairs(self):
        payload = request.get_json(silent=True) or {}
        csv_text = payload.get("csv_text", "")
        ctrl = MatchingController(self._db())
        ok, msg, errors = ctrl.import_evaluation_pairs_csv(int(g.current_user["id"]), csv_text)
        return jsonify({"ok": ok, "message": msg, "warnings": errors}), (200 if ok else 400)

    @role_required("admin")
    def api_evaluation_report(self):
        ctrl = MatchingController(self._db())
        return jsonify(ctrl.run_evaluation_report())