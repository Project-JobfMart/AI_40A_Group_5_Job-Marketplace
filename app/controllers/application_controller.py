"""Applications, status pipeline, and notifications controller (Stories 14, 15, 16, 22, 26)."""

from typing import Any, Dict, List, Optional, Tuple

from app.models.application_model import ApplicationModel, VALID_STATUSES
from app.models.job_model import JobModel
from app.models.profile_model import ProfileModel


class ApplicationController:
    """Handles seeker applications, employer applicant management, and notifications."""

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
        seeker = self.profiles.get_candidate_profile(user_id)
        seeker_name = seeker["name"] if seeker else "A candidate"
        self.apps.create_notification(
            user_id=int(job["employer_user_id"]),
            message=f"New application from {seeker_name} for {job['title']}.",
            link=f"/employer/jobs/{job_id}/applicants",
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

        self.apps.update_status(app_id, new_status)
        self.apps.create_notification(
            user_id=int(app_row["user_id"]),
            message=(
                f"Application status updated to '{new_status}' for "
                f"{app_row['job_title']} at {app_row['company_name']}."
            ),
            link="/seeker/applications",
        )
        return True, f"Updated {app_row['candidate_name']} to '{new_status}'.", int(app_row["job_id"])

    def get_employer_dashboard_summary(self, employer_user_id: int) -> Dict[str, Any]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        if not company:
            return {
                "company": None,
                "jobs": [],
                "stats": {
                    "total_jobs": 0,
                    "open_jobs": 0,
                    "closed_jobs": 0,
                    "total_applicants": 0,
                    "shortlisted_count": 0,
                    "interview_count": 0,
                },
            }

        jobs = self.jobs.list_company_jobs(int(company["id"]))
        app_stats = self.apps.count_company_applicants(int(company["id"]))
        open_jobs = sum(1 for j in jobs if j["status"] == "open")
        closed_jobs = sum(1 for j in jobs if j["status"] == "closed")
        return {
            "company": company,
            "jobs": jobs,
            "stats": {
                "total_jobs": len(jobs),
                "open_jobs": open_jobs,
                "closed_jobs": closed_jobs,
                **app_stats,
            },
        }
