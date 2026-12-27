"""Administrator alerts: event generation and alert management."""

import logging
import math

from flask import url_for

from app.models.alert_model import AlertModel

logger = logging.getLogger(__name__)

PRIORITIES = ("high", "medium", "low")
CATEGORIES = ("users", "jobs", "moderation", "applications", "security")
STATUSES = ("read", "unread")


def safe_link(link):
    """Return the link only if it is a path on this site, otherwise None."""
    if (
        not link
        or not link.startswith("/")
        or link.startswith("//")
        or "\\" in link
        or any(ord(ch) < 32 for ch in link)
    ):
        return None
    return link


class AlertService:
    """Creates alerts. A failure here never breaks the action that triggered it."""

    APPLICATION_MILESTONES = (10, 25, 50, 100)

    def __init__(self, db, model=None) -> None:
        self.db = db
        self.model = model or AlertModel(db)

    def emit(self, title, message, category, priority="low",
             endpoint=None, dedupe_key=None, endpoint_args=None) -> bool:
        try:
            link = safe_link(url_for(endpoint, **(endpoint_args or {}))) if endpoint else None
            self.model.create(
                title[:150], message[:500], category, priority, link, dedupe_key
            )
            return True
        except Exception:
            logger.exception("Could not create admin alert: %s", title)
            return False

    def _name(self, sql, row_id, fallback):
        try:
            row = self.db.fetch_one(sql, (int(row_id),))
            return row["name"] if row and row.get("name") else fallback
        except Exception:
            logger.exception("Could not look up a name for an admin alert")
            return fallback

    def _user(self, user_id):
        return self._name("SELECT name FROM users WHERE id = %s",
                          user_id, f"User #{user_id}")

    def _job(self, job_id):
        return self._name("SELECT title AS name FROM jobs WHERE id = %s",
                          job_id, f"Job #{job_id}")

    def _company(self, company_id):
        return self._name("SELECT name FROM companies WHERE id = %s",
                          company_id, f"Company #{company_id}")

    # ---------- Users ----------

    def user_registered(self, user_id, name, role):
        kind = {"seeker": "job seeker", "employer": "employer"}.get(role, "user")
        return self.emit(
            f"New {kind} registration", f"{name} registered as a {kind}.",
            "users", "low", "admin.users", f"user_registered:{int(user_id)}",
        )

    def user_status_changed(self, user_id, active):
        state = "reactivated" if active else "deactivated"
        return self.emit(
            f"User account {state}",
            f"The account of {self._user(user_id)} was {state}.",
            "users", "low", "admin.users",
        )

    # ---------- Jobs ----------

    def job_published(self, job_id):
        return self.emit(
            "New job published", f"\u201c{self._job(job_id)}\u201d was published.",
            "jobs", "low", "admin.moderation", f"job_published:{int(job_id)}",
        )

    def job_updated(self, job_id):
        return self.emit(
            "Job updated", f"\u201c{self._job(job_id)}\u201d was updated.",
            "jobs", "low", "admin.moderation",
        )

    def job_status_changed(self, job_id, status):
        title = {"closed": "Job closed", "removed": "Job removed",
                 "open": "Job reopened"}[status]
        return self.emit(
            title, f"\u201c{self._job(job_id)}\u201d is now {status}.",
            "jobs", "low", "admin.moderation",
        )

    # ---------- Company verification ----------

    def verification_requested(self, company_id):
        return self.emit(
            "Company verification requested",
            f"{self._company(company_id)} requested verification.",
            "moderation", "medium", "admin.moderation",
        )

    def verification_changed(self, company_id, verified):
        outcome = "completed" if verified else "removed"
        return self.emit(
            f"Company verification {outcome}",
            f"Verification {outcome} for {self._company(company_id)}.",
            "moderation", "low", "admin.moderation",
        )

    # ---------- Job reports ----------

    def job_reported(self, report_id, job_id, reason):
        job = self._job(job_id)
        return self.emit(
            "New Job Report Received",
            f"\u201c{job}\u201d was reported for: {reason}.",
            "moderation",
            "high",
            "admin.report_detail",
            f"job_report:{int(report_id)}",
            {"report_id": int(report_id)},
        )

    # ---------- Applications ----------

    def application_submitted(self, application_id, job_id):
        job = self._job(job_id)
        self.emit(
            "New job application", f"A new application was received for \u201c{job}\u201d.",
            "applications", "low", "admin.dashboard",
            f"application:{int(application_id)}",
        )
        try:
            row = self.db.fetch_one(
                "SELECT COUNT(*) AS n FROM applications WHERE job_id = %s",
                (int(job_id),),
            )
            total = int(row["n"])
        except Exception:
            logger.exception("Could not count applications for job %s", job_id)
            return
        for milestone in self.APPLICATION_MILESTONES:
            if total >= milestone:
                self.emit(
                    "High application activity",
                    f"\u201c{job}\u201d has reached {milestone} applications.",
                    "applications", "low", "admin.dashboard",
                    f"job_applications:{int(job_id)}:{milestone}",
                )


class AlertController:
    """Listing and management of alerts for the administrator panel."""

    PER_PAGE = 20

    def __init__(self, db, model=None) -> None:
        self.model = model or AlertModel(db)

    @staticmethod
    def clean_filters(source):
        def pick(key, allowed):
            value = source.get(key, "")
            return value if value in allowed else ""

        return {
            "status": pick("status", STATUSES),
            "priority": pick("priority", PRIORITIES),
            "category": pick("category", CATEGORIES),
            "q": source.get("q", "").strip()[:100],
        }

    def page_data(self, args):
        filters = self.clean_filters(args)
        total = self.model.count(**filters)
        pages = max(1, math.ceil(total / self.PER_PAGE))
        try:
            page = int(args.get("page", 1))
        except (TypeError, ValueError):
            page = 1
        page = min(max(page, 1), pages)
        return {
            "alerts": self.model.search(
                self.PER_PAGE, (page - 1) * self.PER_PAGE, **filters
            ),
            "stats": self.model.stats(),
            "filters": filters,
            "page": page,
            "pages": pages,
            "total": total,
            "categories": CATEGORIES,
            "priorities": PRIORITIES,
        }

    def get(self, alert_id):
        alert = self.model.find(alert_id)
        if alert:
            alert["link"] = safe_link(alert.get("link"))
        return alert

    def open(self, alert_id):
        if not self.model.find(alert_id):
            return False
        self.model.mark_read(alert_id)
        return True

    def mark_read(self, alert_id):
        if not self.open(alert_id):
            return False, "Alert not found."
        return True, "Alert marked as read."

    def mark_all_read(self):
        self.model.mark_all_read()
        return True, "All alerts marked as read."

    def delete(self, alert_id):
        if not self.model.delete(alert_id):
            return False, "Alert not found."
        return True, "Alert deleted."

    def clear_read(self):
        count = self.model.clear_read()
        return True, f"Cleared {count} read alert(s)."

    def unread_count(self):
        return self.model.count(status="unread")