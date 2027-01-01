
"""Application and status workflow controller (Stories 14-16)."""

import logging
from typing import Any, Dict, List, Optional, Tuple
from flask import current_app, url_for

from app.controllers.alert_controller import AlertService
from app.models.application_model import ApplicationModel, VALID_STATUSES
from app.models.job_model import JobModel, is_expired
from app.models.profile_model import ProfileModel
from app.services.mailer import Mailer

logger = logging.getLogger(__name__)


class ApplicationController:
    """Handles seeker applications and employer applicant management."""

    def __init__(self, db) -> None:
        self.db = db
        self.apps = ApplicationModel(db)
        self.jobs = JobModel(db)
        self.profiles = ProfileModel(db)

    def get_employer_dashboard_summary(self, employer_user_id: int) -> Dict[str, Any]:
        """Return job and application statistics for employer dashboard."""

        company = self.profiles.get_company_by_owner(int(employer_user_id))

        status_breakdown = {
            "Applied": 0,
            "Under Review": 0,
            "Shortlisted": 0,
            "Interview": 0,
            "Offered": 0,
            "Rejected": 0,
        }

        if not company:
            return {
                "open_jobs": 0,
                "total_jobs": 0,
                "total_applicants": 0,
                "shortlisted_count": 0,
                "interview_count": 0,
                "status_breakdown": status_breakdown,
            }

        stats = self.db.fetch_one(
            """
            SELECT
                COUNT(DISTINCT j.id) AS total_jobs,
                COUNT(DISTINCT CASE WHEN j.status = 'open' THEN j.id END) AS open_jobs,
                COUNT(a.id) AS total_applicants,
                SUM(CASE WHEN a.status = 'Shortlisted' THEN 1 ELSE 0 END) AS shortlisted_count,
                SUM(CASE WHEN a.status = 'Interview' THEN 1 ELSE 0 END) AS interview_count,
                SUM(CASE WHEN a.status = 'Applied' THEN 1 ELSE 0 END) AS applied_count,
                SUM(CASE WHEN a.status = 'Under Review' THEN 1 ELSE 0 END) AS under_review_count,
                SUM(CASE WHEN a.status = 'Offered' THEN 1 ELSE 0 END) AS offered_count,
                SUM(CASE WHEN a.status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_count
            FROM jobs j
            LEFT JOIN applications a ON a.job_id = j.id
            WHERE j.company_id = %s
            """,
            (int(company["id"]),),
        )

        stats = stats or {}

        status_breakdown = {
            "Applied": int(stats.get("applied_count") or 0),
            "Under Review": int(stats.get("under_review_count") or 0),
            "Shortlisted": int(stats.get("shortlisted_count") or 0),
            "Interview": int(stats.get("interview_count") or 0),
            "Offered": int(stats.get("offered_count") or 0),
            "Rejected": int(stats.get("rejected_count") or 0),
        }

        return {
            "open_jobs": int(stats.get("open_jobs") or 0),
            "total_jobs": int(stats.get("total_jobs") or 0),
            "total_applicants": int(stats.get("total_applicants") or 0),
            "shortlisted_count": int(stats.get("shortlisted_count") or 0),
            "interview_count": int(stats.get("interview_count") or 0),
            "status_breakdown": status_breakdown,
        }

    def apply_to_job(self, user_id: int, job_id: int, cover_note: str) -> Tuple[bool, str, Optional[int]]:
        job = self.jobs.get_job_by_id(job_id)
        if not job or job.get("status") != "open":
            return False, "This job is not open for applications.", None

        if is_expired(job):
            return False, "The deadline for this job has passed.", None

        if self.apps.find_by_job_and_user(job_id, user_id):
            return False, "You have already applied to this position.", None

        app_id = self.apps.create_application(job_id, user_id, cover_note)

        # Generate an administrator alert after successful application submission.
        try:
            AlertService(self.db).application_submitted(app_id, job_id)
        except Exception:
            logger.exception("Non-critical follow-up failed in apply_to_job")

        self.apps.create_notification(
            int(job["employer_user_id"]),
            f"A new application was submitted for {job['title']}.",
            f"/employer/jobs/{job_id}/applicants",
        )
        return True, f"Application submitted to {job['company_name']}.", app_id

    @staticmethod
    def _email_candidate(app_row: Dict[str, Any], text: str) -> None:
        link = url_for("applications.seeker_applications", _external=True)
        Mailer.send_or_log(
            current_app.config,
            app_row["candidate_email"],
            f"Application update: {app_row['job_title']}",
            f"Hello {app_row['candidate_name']},\n\n{text}\n\nView your applications: {link}",
        )

    def withdraw_application(self, user_id: int, app_id: int) -> Tuple[bool, str]:
        app_row = self.apps.find_by_id(app_id)
        if not app_row or int(app_row["user_id"]) != int(user_id):
            return False, "Application not found."
        if app_row["status"] == "Rejected":
            return False, "A rejected application cannot be withdrawn."

        self.apps.delete_by_id(app_id)
        self.apps.create_notification(
            int(app_row["employer_user_id"]),
            f"{app_row['candidate_name']} withdrew their application for {app_row['job_title']}.",
            f"/employer/jobs/{app_row['job_id']}/applicants",
        )
        return True, "Application withdrawn."

    def get_employer_applicants(
        self,
        employer_user_id: int,
        job_id: int,
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        job = self.jobs.get_job_by_id(job_id)
        if not company or not job or int(job["company_id"]) != int(company["id"]):
            return None, [], "Forbidden: you can only view applicants for your own jobs."

        applicants = self.apps.list_job_applicants(job_id)
        for item in applicants:
            item["skills"] = self.profiles.get_candidate_skills(int(item["user_id"]))
        return job, applicants, None

    def update_application_status(
        self,
        employer_user_id: int,
        app_id: int,
        new_status: str,
    ) -> Tuple[bool, str, Optional[int]]:
        if new_status not in VALID_STATUSES:
            return False, "Invalid application status.", None

        app_row = self.apps.find_by_id(app_id)
        if not app_row:
            return False, "Application not found.", None

        if int(app_row["employer_user_id"]) != int(employer_user_id):
            return False, "Forbidden: you do not own this job posting.", None

        if not self.apps.update_status(app_id, new_status):
            return False, "Application status could not be updated.", None

        if app_row["status"] != new_status:
            self.apps.create_notification(
                int(app_row["user_id"]),
                f"Your application for {app_row['job_title']} was updated to {new_status}.",
                "/seeker/applications",
            )
            self._email_candidate(
                app_row,
                f"Your application for {app_row['job_title']} at {app_row['company_name']} "
                f"is now: {new_status}.",
            )

        return True, f"Updated {app_row['candidate_name']} to '{new_status}'.", int(app_row["job_id"])

    def list_applicants_by_status(self, employer_user_id: int, status: str) -> List[Dict[str, Any]]:
        """Return applicants of one status across all jobs of this employer."""
        company = self.profiles.get_company_by_owner(int(employer_user_id))
        if not company or status not in VALID_STATUSES:
            return []

        def fmt_time(value):
            if value is None:
                return None
            hh, mm = str(value).split(":")[:2]
            return f"{int(hh):02d}:{mm}"

        def fmt_date(value):
            return str(value)[:10] if value else None

        rows = []
        for job in self.jobs.list_company_jobs(int(company["id"])):
            for item in self.apps.list_job_applicants(int(job["id"])):
                if item.get("status") != status:
                    continue
                rows.append({
                    "candidate_name": item.get("candidate_name"),
                    "candidate_email": item.get("candidate_email"),
                    "headline": item.get("headline"),
                    "cover_note": item.get("cover_note"),
                    "experience_years": item.get("experience_years"),
                    "job_title": job["title"],
                    "created_date": fmt_date(item.get("created_at")),
                    "updated_date": fmt_date(item.get("updated_at")),
                    "interview_date": str(item["interview_date"]) if item.get("interview_date") else None,
                    "interview_time": fmt_time(item.get("interview_time")),
                    "interview_type": item.get("interview_type"),
                })
        return rows

    def schedule_interview(
        self,
        employer_user_id: int,
        app_id: int,
        interview_date: str,
        interview_time: str,
        interview_type: str,
        interview_location: Optional[str] = None,
        meeting_link: Optional[str] = None,
        interview_instructions: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[int]]:
        """Schedule or reschedule an interview and notify the candidate."""

        from datetime import date, time

        app_row = self.apps.find_by_id(app_id)

        if not app_row:
            return False, "Application not found.", None

        if int(app_row["employer_user_id"]) != int(employer_user_id):
            return False, "You do not have permission to schedule this interview.", None

        try:
            date.fromisoformat(interview_date)
        except (ValueError, TypeError):
            return False, "Please select a valid interview date.", None

        try:
            time.fromisoformat(interview_time)
        except (ValueError, TypeError):
            return False, "Please select a valid interview time.", None

        if interview_type not in ["Online", "In-person"]:
            return False, "Please select a valid interview type.", None

        interview_location = (interview_location or "").strip()
        meeting_link = (meeting_link or "").strip()
        interview_instructions = (interview_instructions or "").strip()

        if interview_type == "In-person" and not interview_location:
            return False, "Please enter the interview location.", None

        if interview_type == "Online" and not meeting_link:
            return False, "Please enter the online meeting link.", None

        if interview_type == "Online":
            interview_location = None
        else:
            meeting_link = None

        result = self.apps.schedule_interview(
            app_id=app_id,
            interview_date=interview_date,
            interview_time=interview_time,
            interview_type=interview_type,
            interview_location=interview_location or None,
            meeting_link=meeting_link or None,
            interview_instructions=interview_instructions or None,
        )

        if not result:
            return False, "Could not save the interview details.", None

        message = (
            f"Interview scheduled for {app_row['job_title']} "
            f"on {interview_date} at {interview_time}."
        )

        self.apps.create_notification(
            int(app_row["user_id"]),
            message,
            "/seeker/applications",
        )

        details = [message, f"Type: {interview_type}"]
        if interview_location:
            details.append(f"Location: {interview_location}")
        if meeting_link:
            details.append(f"Meeting link: {meeting_link}")
        if interview_instructions:
            details.append(f"Instructions: {interview_instructions}")
        self._email_candidate(app_row, "\n".join(details))

        return (
            True,
            f"Interview scheduled successfully for {app_row['candidate_name']}.",
            int(app_row["job_id"]),
        )
