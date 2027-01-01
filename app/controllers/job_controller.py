"""Job publishing, management, search, and filtering (Stories 10-12, 17-18)."""

import logging
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flask import current_app

from app.controllers.alert_controller import AlertService
from app.matching.explain import evaluate_match
from app.models.application_model import ApplicationModel
from app.models.job_model import JobModel, today_nepal
from app.models.profile_model import ProfileModel

VALID_JOB_TYPES = {"Full-time", "Part-time", "Internship", "Contract", "Remote"}

logger = logging.getLogger(__name__)


class JobController:
    """Handles employer job management and seeker discovery."""

    def __init__(self, db) -> None:
        self.db = db
        self.jobs = JobModel(db)
        self.profiles = ProfileModel(db)
        self.applications = ApplicationModel(db)

    @staticmethod
    def _parse_skill_csv(raw: str) -> List[str]:
        parts = [p.strip() for p in (raw or "").split(",")]
        return [p for p in parts if p]

    def create_or_update_job(
        self,
        employer_user_id: int,
        form_data: Dict[str, Any],
        job_id: Optional[int] = None,
    ) -> Tuple[bool, str, Optional[int]]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        if not company:
            return False, "Please create your company profile before posting a job.", None

        title = (form_data.get("title") or "").strip()
        description = (form_data.get("description") or "").strip()
        location = (form_data.get("location") or "").strip()
        job_type = (form_data.get("type") or "Full-time").strip()
        salary = (form_data.get("salary") or "Negotiable").strip()
        education = (form_data.get("education") or "Bachelors").strip()
        remote_ok = str(form_data.get("remote_ok", "")).lower() in {"1", "true", "on", "yes"}

        if len(title) < 3:
            return False, "Job title must be at least 3 characters.", None
        if len(description) < 20:
            return False, "Job description must be at least 20 characters.", None
        if not location:
            return False, "Job location is required.", None
        if len(location) > 100:
            return False, "Job location must be 100 characters or fewer.", None
        if job_type not in VALID_JOB_TYPES:
            return False, "Invalid job type selected.", None

        try:
            min_exp = max(0, int(form_data.get("min_experience") or 0))
            salary_min_npr = max(0, int(form_data.get("salary_min_npr") or 0))
        except (TypeError, ValueError):
            return False, "Minimum experience and salary minimum must be whole numbers.", None

        req_skills = self._parse_skill_csv(form_data.get("required_skills", ""))
        nice_skills = self._parse_skill_csv(form_data.get("nice_skills", ""))
        if not req_skills:
            return False, "Please include at least one required skill (comma-separated).", None

        deadline = str(form_data.get("deadline") or "").strip() or None
        if deadline:
            try:
                deadline = date.fromisoformat(deadline).isoformat()
            except ValueError:
                return False, "Application deadline must be a valid date.", None

            old = self.jobs.get_job_by_id(job_id) if job_id else None
            unchanged = bool(old) and str(old.get("deadline")) == deadline
            if deadline < today_nepal() and not unchanged:
                return False, "Application deadline cannot be in the past.", None

        company_id = int(company["id"])

        if job_id is None:
            new_id = self.jobs.create_job(
                company_id=company_id,
                title=title,
                description=description,
                location=location,
                job_type=job_type,
                salary=salary,
                salary_min_npr=salary_min_npr,
                min_experience=min_exp,
                education=education,
                remote_ok=remote_ok,
                required_skills=req_skills,
                nice_skills=nice_skills,
            )

            if deadline:
                self.jobs.set_deadline(new_id, company_id, deadline)

            # Generate an administrator alert after the job is published.
            try:
                AlertService(self.db).job_published(new_id)
            except Exception:
                logger.exception("Non-critical follow-up failed in create_or_update_job")

            try:
                self.db.execute(
                    "INSERT INTO audit_logs (actor_id, action, target, details) "
                    "VALUES (%s, %s, %s, %s)",
                    (int(employer_user_id), "job_posted", str(new_id), title),
                )
            except Exception:
                logger.exception("Could not record published job %s", new_id)

            try:
                self._notify_matching_seekers(new_id)
            except Exception:
                logger.exception("Could not notify seekers about published job %s", new_id)

            return True, f"Published job '{title}'.", new_id

        existing = self.jobs.get_job_by_id(job_id)
        if not existing or int(existing["company_id"]) != company_id:
            return False, "Forbidden: you can only edit your own job postings.", None

        self.jobs.update_job(
            job_id=job_id,
            company_id=company_id,
            title=title,
            description=description,
            location=location,
            job_type=job_type,
            salary=salary,
            salary_min_npr=salary_min_npr,
            min_experience=min_exp,
            education=education,
            remote_ok=remote_ok,
            required_skills=req_skills,
            nice_skills=nice_skills,
        )

        if "deadline" in form_data:
            self.jobs.set_deadline(job_id, company_id, deadline)

        # Generate an administrator alert after the job is updated.
        try:
            AlertService(self.db).job_updated(job_id)
        except Exception:
            logger.exception("Non-critical follow-up failed in create_or_update_job")

        return True, f"Updated job '{title}'.", job_id

    def _notify_matching_seekers(self, job_id: int) -> None:
        job = self.jobs.get_job_by_id(job_id)
        if not job:
            return

        threshold = int(current_app.config.get("JOB_MATCH_NOTIFICATION_THRESHOLD", 70))
        seekers = self.db.fetch_all(
            "SELECT id FROM users WHERE role = %s AND active = %s AND verified = %s",
            ("seeker", 1, 1),
        )
        link = f"/jobs/{int(job_id)}"
        for seeker in seekers:
            user_id = int(seeker["id"])
            candidate = self.profiles.get_candidate_profile(user_id)
            if not candidate:
                continue
            candidate["skills"] = self.profiles.get_candidate_skills(user_id)
            score = evaluate_match(candidate, job, mode="rules")["total"]
            if score < threshold:
                continue
            if self.db.fetch_one(
                "SELECT id FROM notifications WHERE user_id = %s AND link = %s LIMIT 1",
                (user_id, link),
            ):
                continue
            self.applications.create_notification(
                user_id,
                f"New job match ({score}%): {job['title']}",
                link,
            )

    def change_job_status(self, employer_user_id: int, job_id: int, status: str) -> Tuple[bool, str]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        existing = self.jobs.get_job_by_id(job_id)

        if not company or not existing or int(existing["company_id"]) != int(company["id"]):
            return False, "Forbidden: you can only manage your own postings."

        if existing.get("status") == "removed":
            return False, "Forbidden: an administrator removed this posting."

        self.jobs.set_job_status(job_id, int(company["id"]), status)

        # Generate an administrator alert after the status changes.
        try:
            AlertService(self.db).job_status_changed(job_id, status)
        except Exception:
            logger.exception("Non-critical follow-up failed in change_job_status")

        return True, f"Job marked as {status}."

    def delete_job(self, employer_user_id: int, job_id: int) -> Tuple[bool, str]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        existing = self.jobs.get_job_by_id(job_id)

        if not company or not existing or int(existing["company_id"]) != int(company["id"]):
            return False, "Forbidden: you can only delete your own postings."

        self.jobs.delete_job(job_id, int(company["id"]))

        # Generate an administrator alert for the deleted job.
        try:
            AlertService(self.db).job_status_changed(job_id, "removed")
        except Exception:
            logger.exception("Non-critical follow-up failed in delete_job")

        return True, "Job posting deleted."

    def browse_jobs(
        self,
        q: str = "",
        location: str = "",
        job_type: str = "",
        max_exp_raw: str = "",
        sort: str = "newest",
        page: int = 1,
    ) -> Dict[str, Any]:
        max_exp: Optional[int] = None
        if str(max_exp_raw).strip() != "":
            try:
                max_exp = max(0, int(max_exp_raw))
            except ValueError:
                max_exp = None

        try:
            page = max(1, int(page))
        except (TypeError, ValueError):
            page = 1

        per_page = 20
        jobs, total = self.jobs.search_jobs(
            q=q,
            location=location,
            job_type=job_type,
            max_experience=max_exp,
            sort=sort,
            page=page,
            per_page=per_page,
        )

        return {
            "jobs": jobs,
            "total": total,
            "page": page,
            "total_pages": max(1, (total + per_page - 1) // per_page),
            "filters": {
                "q": q,
                "location": location,
                "type": job_type,
                "max_exp": "" if max_exp is None else str(max_exp),
                "sort": sort,
            },
        }