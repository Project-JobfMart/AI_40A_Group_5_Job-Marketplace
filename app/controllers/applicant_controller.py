"""
The routes already require the 'employer' role. This controller adds the
second lock: the job must belong to the logged-in employer. Anything that is
missing OR belongs to someone else gives the same 404, so an employer cannot
even find out whether another employer's job exists.
"""
import os

from flask import abort, current_app, render_template, request, send_from_directory
from werkzeug.security import safe_join
from werkzeug.utils import secure_filename

from app.controllers.base_controller import BaseController
from app.models.application import Application
from app.models.candidate_profile import CandidateProfile
from app.models.candidate_skill import CandidateSkill
from app.models.job import Job

# Only these CV file types may ever be sent (User Story #9 accepts PDF/DOCX).
ALLOWED_CV_EXTENSIONS = (".pdf", ".docx")


class ApplicantController(BaseController):
    def __init__(self):
        self.job_model = Job()
        self.application_model = Application()
        self.skill_model = CandidateSkill()

    # ── 1. List of applicants for one job ───────────────────

    def view_applicants(self, job_id):
        job = self._get_owned_job_or_404(job_id)
        applicants = self.application_model.find_applicants_for_job(
            job_id, self.get_current_user_id()
        )
        return render_template("employer/applicants.html", job=job, applicants=applicants)

    # ── 2. One applicant: profile + CV ──────────────────────

    def view_applicant(self, job_id, application_id):
        job = self._get_owned_job_or_404(job_id)
        applicant = self._get_owned_applicant_or_404(job_id, application_id)

        candidate_id = applicant["candidate_id"]
        profile = CandidateProfile.get_by_user(candidate_id) or {}
        skills = self.skill_model.find_by_user(candidate_id)
        cv = self.application_model.find_cv(candidate_id)
        cv_available = self._resolve_cv_file(cv) is not None

        return render_template(
            "employer/applicant_detail.html",
            job=job, applicant=applicant, profile=profile, skills=skills,
            cv=cv, cv_available=cv_available,
        )

    # ── 3. Download the CV ──────────────────────────────────

    def download_cv(self, job_id, application_id):
        self._get_owned_job_or_404(job_id)
        applicant = self._get_owned_applicant_or_404(job_id, application_id)

        cv = self.application_model.find_cv(applicant["candidate_id"])
        resolved = self._resolve_cv_file(cv)
        if resolved is None:
            abort(404)
        folder, stored_name = resolved

        download_name = secure_filename((cv.get("cv_original_name") or "")) or stored_name
        response = send_from_directory(
            folder, stored_name, as_attachment=True, download_name=download_name
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "private, no-store"
        return response

    def update_status(self, job_id, application_id):
        self._get_owned_applicant_or_404(job_id, application_id)
        status = request.form.get("status")
        if status not in ("shortlisted", "rejected"):
            return self.flash_and_redirect(
                "Choose a valid applicant status.",
                "warning",
                "applicant.view_applicants",
                job_id=job_id,
            )

        updated = self.application_model.update_status(
            application_id, job_id, self.get_current_user_id(), status
        )
        if not updated:
            abort(404)

        return self.flash_and_redirect(
            "Applicant status updated.",
            "success",
            "applicant.view_applicants",
            job_id=job_id,
        )

    # ── Helpers ─────────────────────────────────────────────

    def _get_owned_job_or_404(self, job_id):
        """The job, but only if it belongs to the logged-in employer."""
        job = self.job_model.find_owned(job_id, self.get_current_user_id())
        if not job:
            abort(404)
        return job

    def _get_owned_applicant_or_404(self, job_id, application_id):
        applicant = self.application_model.find_applicant(
            application_id, job_id, self.get_current_user_id()
        )
        if not applicant:
            abort(404)
        return applicant

    @staticmethod
    def _cv_folder():
        """Folder that holds CV files (set CV_UPLOAD_FOLDER in app.config to change it)."""
        return current_app.config.get("CV_UPLOAD_FOLDER") or os.path.join(
            current_app.instance_path, "cv_uploads"
        )

    def _resolve_cv_file(self, cv):
        """Return (folder, filename) if the CV file exists AND is safe to send, else None.

        The filename comes from the database, so we still treat it as untrusted:
        no folders, no '..', only PDF/DOCX, and the final path must stay
        inside the CV folder.
        """
        if not cv:
            return None
        name = cv.get("cv_filename") or ""
        if (not name or name != os.path.basename(name) or "\\" in name
                or name.startswith(".")
                or os.path.splitext(name)[1].lower() not in ALLOWED_CV_EXTENSIONS):
            return None
        folder = self._cv_folder()
        full_path = safe_join(folder, name)
        if full_path is None or not os.path.isfile(full_path):
            return None
        return folder, name
