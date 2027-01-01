"""Job seeker report submission and administrator report moderation."""

import logging
import math
from urllib.parse import urlsplit


from app.controllers.admin_controller import AdminController
from app.controllers.alert_controller import AlertService
from app.models.job_report_model import JobReportModel, REPORT_REASONS, REPORT_STATUSES

logger = logging.getLogger(__name__)


class JobReportController:
    PER_PAGE = 20

    def __init__(self, db, model=None) -> None:
        self.db = db
        self.model = model or JobReportModel(db)

    @staticmethod
    def clean_text(value: str, limit: int) -> str:
        return " ".join((value or "").strip().split())[:limit]

    @staticmethod
    def valid_evidence_url(value: str) -> bool:
        value = (value or "").strip()
        if not value:
            return True
        if len(value) > 500 or any(ch.isspace() for ch in value):
            return False
        try:
            parsed = urlsplit(value)
        except ValueError:
            return False
        return parsed.scheme.lower() in ("http", "https") and bool(parsed.netloc)

    def submit(self, job_id: int, reporter_id: int, reason: str,
               description: str, evidence_url: str) -> tuple:
        reason = (reason or "").strip()
        description = self.clean_text(description, 2000)
        evidence_url = (evidence_url or "").strip()

        if reason not in REPORT_REASONS:
            return False, "Please select a valid report reason.", None
        if not description:
            return False, "Additional explanation is required.", None
        if not self.valid_evidence_url(evidence_url):
            return False, "Evidence URL must be a valid HTTP or HTTPS URL.", None

        job = self.db.fetch_one(
            """
            SELECT j.id, j.title, c.owner_id AS employer_id
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE j.id = %s
            """,
            (int(job_id),),
        )
        if not job:
            return False, "The reported job could not be found.", None
        if int(job["employer_id"]) == int(reporter_id):
            return False, "You cannot report a job that belongs to you.", None

        if self.model.find_pending(job_id, reporter_id):
            return False, "You already have a pending report for this job.", None

        report_id = self.model.create(
            job_id,
            int(job["employer_id"]),
            int(reporter_id),
            reason,
            description,
            evidence_url,
        )
        if not report_id:
            return False, "Could not submit the report.", None

        try:
            AlertService(self.db).job_reported(
                report_id,
                int(job_id),
                reason,
            )
        except Exception:
            logger.exception("Non-critical follow-up failed in submit")

        return True, "Your report was submitted for administrator review.", report_id

    def page_data(self, args):
        status = args.get("status", "")
        reason = args.get("reason", "")
        q = args.get("q", "").strip()[:100]
        if status not in REPORT_STATUSES:
            status = ""
        if reason not in REPORT_REASONS:
            reason = ""
        total = self.model.count(status=status, reason=reason, q=q)
        pages = max(1, math.ceil(total / self.PER_PAGE))
        try:
            page = int(args.get("page", 1))
        except (TypeError, ValueError):
            page = 1
        page = min(max(page, 1), pages)
        return {
            "reports": self.model.search(
                self.PER_PAGE,
                (page - 1) * self.PER_PAGE,
                status=status,
                reason=reason,
                q=q,
            ),
            "stats": self.model.stats(),
            "filters": {"status": status, "reason": reason, "q": q},
            "page": page,
            "pages": pages,
            "total": total,
            "statuses": REPORT_STATUSES,
            "reasons": REPORT_REASONS,
        }

    def detail(self, report_id: int):
        return self.model.find_detail(report_id)

    def update_status(self, report_id: int, actor_id: int, status: str,
                      admin_notes: str) -> tuple:
        if status not in REPORT_STATUSES:
            return False, "Invalid report status."
        report = self.model.find_detail(report_id)
        if not report:
            return False, "Report not found."
        notes = self.clean_text(admin_notes, 2000)
        affected = self.model.update_review(report_id, status, notes, actor_id)
        if affected <= 0:
            return False, "Could not update the report."
        try:
            self.db.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) "
                "VALUES (%s, %s, %s, %s)",
                (
                    int(actor_id),
                    f"job_report_{status}",
                    str(report_id),
                    notes,
                ),
            )
        except Exception:
            logger.exception("Non-critical follow-up failed in update_status")
        return True, f"Report marked as {status}."

    def remove_reported_job(self, report_id: int, actor_id: int,
                            admin_notes: str) -> tuple:
        report = self.model.find_detail(report_id)
        if not report:
            return False, "Report not found."
        ok, message = AdminController(self.db).moderate_job(
            actor_id,
            int(report["job_id"]),
            "removed",
            self.clean_text(admin_notes, 2000),
        )
        if ok:
            self.update_status(report_id, actor_id, "resolved", admin_notes)
        return ok, message

    def deactivate_employer(self, report_id: int, actor_id: int,
                            admin_notes: str) -> tuple:
        report = self.model.find_detail(report_id)
        if not report:
            return False, "Report not found."
        ok, message = AdminController(self.db).toggle_user(
            actor_id,
            int(report["employer_id"]),
            False,
        )
        if ok:
            self.update_status(report_id, actor_id, "resolved", admin_notes)
        return ok, message
