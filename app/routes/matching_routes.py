def api_match_job(self, job_id: int):
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"
        ctrl = MatchingController(self._db())
        res = ctrl.score_seeker_against_job(int(g.current_user["id"]), job_id, mode=mode)
        if not res:
            return jsonify({"error": "Job or candidate profile not found."}), 404
        return jsonify(res)