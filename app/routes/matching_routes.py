"""OOP MatchingRouter Blueprint (Stories 21, 23-25, 27, 28 HTML & JSON APIs)."""

import csv
import io

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    Response,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.auth_controller import role_required
from app.controllers.matching_controller import MatchingController


class MatchingRouter:
    """Encapsulates explainable matching APIs, skill guidance, and admin evaluation."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("matching", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        # HTML routes
        bp.add_url_rule("/seeker/guidance", view_func=self.skill_guidance, methods=["GET"])
        bp.add_url_rule("/admin/evaluation", view_func=self.admin_evaluation, methods=["GET"])
        bp.add_url_rule(
            "/admin/evaluation/export",
            view_func=self.export_evaluation,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/admin/evaluation/taxonomy",
            view_func=self.import_taxonomy,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/admin/evaluation/pairs",
            view_func=self.import_pairs,
            methods=["POST"],
        )

        # JSON APIs (Stories 21, 23-25, 27, 28)
        bp.add_url_rule("/api/match/<int:job_id>", view_func=self.api_match_job, methods=["GET"])
        bp.add_url_rule("/api/seeker/guidance", view_func=self.api_skill_guidance, methods=["GET"])
        bp.add_url_rule(
            "/api/employer/jobs/<int:job_id>/rank",
            view_func=self.api_rank_applicants,
            methods=["GET"],
        )
        bp.add_url_rule(
            "/api/admin/evaluation/taxonomy",
            view_func=self.api_import_taxonomy,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/api/admin/evaluation/pairs",
            view_func=self.api_import_pairs,
            methods=["POST"],
        )
        bp.add_url_rule(
            "/api/admin/evaluation/report",
            view_func=self.api_evaluation_report,
            methods=["GET"],
        )

    @role_required("seeker")
    def skill_guidance(self):
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"
        ctrl = MatchingController(self._db())
        guidance = ctrl.get_skill_guidance_for_seeker(int(g.current_user["id"]), mode=mode)
        return render_template("seeker/skill_guidance.html", guidance=guidance, mode=mode)

    @role_required("seeker")
    def api_skill_guidance(self):
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"
        ctrl = MatchingController(self._db())
        return jsonify(ctrl.get_skill_guidance_for_seeker(int(g.current_user["id"]), mode=mode))

    @role_required("seeker")
    def api_match_job(self, job_id: int):
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"
        ctrl = MatchingController(self._db())
        res = ctrl.score_seeker_against_job(int(g.current_user["id"]), job_id, mode=mode)
        if not res:
            return jsonify({"error": "Job or candidate profile not found."}), 404
        return jsonify(res)

    @role_required("employer")
    def api_rank_applicants(self, job_id: int):
        mode = request.args.get("mode", "hybrid")
        if mode not in {"rules", "semantic", "hybrid"}:
            mode = "hybrid"
        ctrl = MatchingController(self._db())
        job, ranked, err = ctrl.rank_applicants_for_job(int(g.current_user["id"]), job_id, mode=mode)
        if err:
            return jsonify({"error": err}), 403
        return jsonify({"job_id": job["id"], "mode": mode, "applicants": ranked})

    @role_required("admin")
    def admin_evaluation(self):
        ctrl = MatchingController(self._db())
        report = ctrl.run_evaluation_report()
        taxonomy_rows = ctrl.matching.list_taxonomy_relations()
        pair_rows = ctrl.matching.list_evaluation_pairs()
        return render_template(
            "admin/evaluation.html",
            report=report,
            taxonomy_count=len(taxonomy_rows),
            taxonomy_sample=taxonomy_rows[:12],
            pair_count=len(pair_rows),
            pair_sample=pair_rows[:15],
        )

    @role_required("admin")
    def export_evaluation(self):
        report = MatchingController(self._db()).run_evaluation_report()
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([
            "status",
            "pair_count",
            "job_count",
            "skipped_missing_entities",
            "taxonomy_edge_count",
            "semantic_backend",
            "mode",
            "precision@3",
            "precision@5",
            "precision@10",
            "ndcg@3",
            "ndcg@5",
            "ndcg@10",
        ])
        modes = report.get("modes", {})
        if modes:
            for mode in ("rules", "semantic", "hybrid"):
                if mode not in modes:
                    continue
                metrics = modes[mode]
                writer.writerow([
                    report.get("status", ""),
                    report.get("pair_count", ""),
                    report.get("job_count", ""),
                    report.get("skipped_missing_entities", ""),
                    report.get("taxonomy_edge_count", ""),
                    report.get("semantic_backend", ""),
                    mode,
                    metrics.get("precision@3", ""),
                    metrics.get("precision@5", ""),
                    metrics.get("precision@10", ""),
                    metrics.get("ndcg@3", ""),
                    metrics.get("ndcg@5", ""),
                    metrics.get("ndcg@10", ""),
                ])
        else:
            writer.writerow([
                report.get("status", ""),
                report.get("pair_count", ""),
                report.get("job_count", ""),
                report.get("skipped_missing_entities", ""),
                report.get("taxonomy_edge_count", ""),
                report.get("semantic_backend", ""),
                "",
                "",
                "",
                "",
                "",
                "",
                "",
            ])
        return Response(
            buffer.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=evaluation_report.csv"},
        )

    @role_required("admin")
    def import_taxonomy(self):
        file_obj = request.files.get("taxonomy_csv")
        csv_text = ""
        if file_obj and file_obj.filename:
            csv_text = file_obj.read().decode("utf-8", errors="replace")
        else:
            csv_text = request.form.get("taxonomy_text", "")

        ctrl = MatchingController(self._db())
        ok, msg, errors = ctrl.import_taxonomy_csv(int(g.current_user["id"]), csv_text)
        flash(msg, "success" if ok else "error")
        if errors:
            flash(f"{len(errors)} row warning(s): {errors[0]}", "warning")
        return redirect(url_for("matching.admin_evaluation"))

    @role_required("admin")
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
