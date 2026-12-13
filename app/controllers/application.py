import pymysql
from flask import jsonify, render_template, request, session

from app.application_rules import (confirmation_message, parse_page, status_filter, total_pages, validate_cover_note,
                                   STATUSES)
from app.controllers.base_controller import BaseController
from app.models.application import Application, serialize

try:
    import config
    PER_PAGE = getattr(config, "PER_PAGE", 10)
except ImportError:  # pragma: no cover
    PER_PAGE = 10

HTTP = {"created": 201, "invalid_note": 400, "not_found": 404, "job_closed": 409, "already_applied": 409}


class ApplicationController(BaseController):
    def __init__(self, apps=None):
        self.apps = apps or Application()

    # ---- the one place where the business rules live ------------------------------------
    def _submit(self, job_id, candidate_id, raw_note):
        note, error = validate_cover_note(raw_note)
        if error:
            return {"code": "invalid_note", "message": error}
        job = self.apps.job_for_apply(job_id)
        if not job:
            return {"code": "not_found", "message": "Job not found."}
        if job["status"] != "open":
            return {"code": "job_closed", "message": "This job is no longer accepting applications.", "job": job}
        try:
            self.apps.create(job_id, candidate_id, note)
        except pymysql.err.IntegrityError as exc:
            if exc.args and exc.args[0] == 1062:  # duplicate (job_id, candidate_id)
                return {"code": "already_applied", "message": "You've already applied to this job.", "job": job,
                        "application": self.apps.find_for_candidate_job(candidate_id, job_id)}
            raise
        return {"code": "created", "message": confirmation_message(job["title"], job["company_name"]), "job": job,
                "application": self.apps.find_for_candidate_job(candidate_id, job_id)}

    # ---- HTML form flow (works without JavaScript) --------------------------------------
    def apply(self, job_id):
        r = self._submit(job_id, self.get_current_user_id(), request.form.get("cover_note"))
        if r["code"] == "created":
            return self.flash_and_redirect(r["message"], "success", "application.my_applications", new=job_id)
        if r["code"] == "not_found":
            return self.flash_and_redirect(r["message"], "warning", "job.browse_jobs")
        category = "info" if r["code"] == "already_applied" else "warning"
        return self.flash_and_redirect(r["message"], category, "job.job_detail", job_id=job_id)

    def my_applications(self):
        uid = self.get_current_user_id()
        status = status_filter(request.args.get("status", ""))
        page = parse_page(request.args.get("page"))
        rows, total = self.apps.list_for_candidate(uid, status, page, PER_PAGE)
        counts = self.apps.counts_by_status(uid)
        return render_template("applications/my_applications.html", rows=rows, counts=counts, all_count=sum(counts.values()),
                               status=status, page=page, pages=total_pages(total, PER_PAGE), statuses=STATUSES,
                               new=parse_page(request.args.get("new")) if request.args.get("new") else 0)

    # ---- JSON API (used by static/applications/applications.js) -------------------------
    def api_apply(self, job_id):
        data = request.get_json(silent=True) or {}
        r = self._submit(job_id, self.get_current_user_id(), data.get("cover_note"))
        body = {"ok": r["code"] == "created", "code": r["code"], "message": r["message"]}
        if r.get("application"):
            body["application"] = serialize(r["application"])
        return jsonify(body), HTTP[r["code"]]

    def api_list(self):
        uid = self.get_current_user_id()
        status = status_filter(request.args.get("status", ""))
        page = parse_page(request.args.get("page"))
        rows, total = self.apps.list_for_candidate(uid, status, page, PER_PAGE)
        return jsonify({"items": [serialize(r) for r in rows], "counts": self.apps.counts_by_status(uid),
                        "total": total, "page": page, "pages": total_pages(total, PER_PAGE)})
