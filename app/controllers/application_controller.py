"""Application and status workflow controller (Stories 14-16)."""

from typing import Any, Dict, List, Optional, Tuple

from app.models.application_model import ApplicationModel, VALID_STATUSES
from app.models.job_model import JobModel
from app.models.profile_model import ProfileModel


class ApplicationController:
    """Handles seeker applications and employer applicant management."""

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


    def __init__(self, db) -> None:
        self.db = db
        self.apps = ApplicationModel(db)
        self.jobs = JobModel(db)
        self.profiles = ProfileModel(db)

    def apply_to_job(self, user_id: int, job_id: int, cover_note: str) -> Tuple[bool, str, Optional[int]]:
        job = self.jobs.get_job_by_id(job_id)
        if not job or job.get("status") != "open":
            return False, "This job is not open for applications.", None

        if self.apps.find_by_job_and_user(job_id, user_id):
            return False, "You have already applied to this position.", None

        app_id = self.apps.create_application(job_id, user_id, cover_note)
        self.apps.create_notification(
            int(job["employer_user_id"]),
            f"A new application was submitted for {job['title']}.",
            f"/employer/jobs/{job_id}/applicants",
        )
        return True, f"Application submitted to {job['company_name']}.", app_id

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
        return True, f"Updated {app_row['candidate_name']} to '{new_status}'.", int(app_row["job_id"])

    
    
def get_employer_dashboard_summary(self, employer_user_id: int) -> Dict[str, Any]:
    """Return job statistics and applicant status breakdown for employer dashboard."""

    company = self.profiles.get_company_by_owner(int(employer_user_id))

    empty_stats = {
        "open_jobs": 0,
        "total_jobs": 0,
        "total_applicants": 0,
        "shortlisted_count": 0,
        "interview_count": 0,
        "status_breakdown": {
            "Applied": 0,
            "Under Review": 0,
            "Shortlisted": 0,
            "Interview": 0,
            "Offered": 0,
            "Rejected": 0,
        },
    }

    if not company:
        return empty_stats

    company_id = int(company["id"])

    stats = self.db.fetch_one(
        """
        SELECT
            COUNT(DISTINCT j.id) AS total_jobs,
            COUNT(DISTINCT CASE WHEN j.status = 'open' THEN j.id END) AS open_jobs,
            COUNT(a.id) AS total_applicants,
            COALESCE(SUM(CASE WHEN a.status = 'Shortlisted' THEN 1 ELSE 0 END), 0) AS shortlisted_count,
            COALESCE(SUM(CASE WHEN a.status = 'Interview' THEN 1 ELSE 0 END), 0) AS interview_count
        FROM jobs j
        LEFT JOIN applications a ON a.job_id = j.id
        WHERE j.company_id = %s
        """,
        (company_id,),
    )

    status_breakdown = empty_stats["status_breakdown"].copy()

    status_rows = self.db.fetch_all(
        """
        SELECT a.status, COUNT(*) AS applicant_count
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        WHERE j.company_id = %s
        GROUP BY a.status
        """,
        (company_id,),
    )

    for row in status_rows:
        if row["status"] in status_breakdown:
            status_breakdown[row["status"]] = int(row["applicant_count"] or 0)

    return {
        "open_jobs": int(stats["open_jobs"] or 0),
        "total_jobs": int(stats["total_jobs"] or 0),
        "total_applicants": int(stats["total_applicants"] or 0),
        "shortlisted_count": int(stats["shortlisted_count"] or 0),
        "interview_count": int(stats["interview_count"] or 0),
        "status_breakdown": status_breakdown,
    }


