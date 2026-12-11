"""
Job Controller
- Post a Job (#10), Manage Postings (#11): employers only.
- Browse Jobs (#12): any logged-in user.
"""
from flask import abort, flash, render_template, request

from app.controllers.base_controller import BaseController
from app.models.company_profile import CompanyProfile
from app.models.job import Job

PER_PAGE = 10
FORM_KEYS = ("title", "description", "location", "job_type", "experience_required",
             "education", "skills_required", "salary_range")


class JobController(BaseController):
    def __init__(self):
        self.job_model = Job()
        self.company_model = CompanyProfile()

    # ── Browse Jobs (User Story #12) ────────────────────────

    def browse_jobs(self):
        keyword = request.args.get("q", "").strip()[:100]
        location = request.args.get("location", "").strip()[:100]
        job_type = request.args.get("job_type", "").strip()
        if job_type not in Job.JOB_TYPES:
            job_type = ""
        experience_level = request.args.get("experience_level", "").strip()
        if experience_level not in Job.EXPERIENCE_LEVELS:
            experience_level = ""
        page = max(request.args.get("page", 1, type=int), 1)

        jobs, total = self.job_model.search_open(
            keyword, location, job_type, page, PER_PAGE, experience_level
        )
        pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
        if page > pages:
            page = pages
            jobs, total = self.job_model.search_open(
                keyword, location, job_type, page, PER_PAGE, experience_level
            )

        return render_template(
            "browse_jobs.html", jobs=jobs, total=total, page=page, pages=pages,
            q=keyword, location=location, job_type=job_type, job_types=Job.JOB_TYPES,
            experience_level=experience_level, experience_levels=Job.EXPERIENCE_LEVELS,
        )

    def job_detail(self, job_id):
        job = self.job_model.find_detail(job_id)
        if not job or (job["status"] != "open" and job["employer_id"] != self.get_current_user_id()):
            abort(404)
        company = self.company_model.find_by_user(job["employer_id"])
        return render_template("job_detail.html", job=job, company=company)

    # ── Post a Job (User Story #10) ─────────────────────────

    def create_job(self):
        user_id = self.get_current_user_id()
        if not self.company_model.find_by_user(user_id):
            return self.flash_and_redirect(
                "Create your company profile before posting a job.", "warning", "company.company"
            )

        if request.method == "POST":
            form = dict(zip(FORM_KEYS, self.get_form_data(*FORM_KEYS)))
            error = self._check(form)
            if error:
                flash(error, "danger")
                return render_template("job_form.html", form=form, job_types=Job.JOB_TYPES,
                                       editing=False)

            self.job_model.create(user_id, self._clean(form))
            return self.flash_and_redirect("Job posted successfully!", "success", "job.my_jobs")

        form = {key: "" for key in FORM_KEYS}
        form["experience_required"] = "0"
        return render_template("job_form.html", form=form, job_types=Job.JOB_TYPES, editing=False)

    # ── Manage Postings (User Story #11) ────────────────────

    def my_jobs(self):
        jobs = self.job_model.find_by_employer(self.get_current_user_id())
        return render_template("my_jobs.html", jobs=jobs)

    def edit_job(self, job_id):
        user_id = self.get_current_user_id()
        job = self.job_model.find_owned(job_id, user_id)
        if not job:
            return self.flash_and_redirect("Job not found.", "danger", "job.my_jobs")

        if request.method == "POST":
            form = dict(zip(FORM_KEYS, self.get_form_data(*FORM_KEYS)))
            error = self._check(form)
            if error:
                flash(error, "danger")
                return render_template("job_form.html", form=form, job_types=Job.JOB_TYPES,
                                       editing=True, job_id=job_id)

            self.job_model.update_owned(job_id, user_id, self._clean(form))
            return self.flash_and_redirect("Job updated successfully!", "success", "job.my_jobs")

        form = {key: ("" if job[key] is None else job[key]) for key in FORM_KEYS}
        return render_template("job_form.html", form=form, job_types=Job.JOB_TYPES,
                               editing=True, job_id=job_id)

    def set_status(self, job_id):
        (status,) = self.get_form_data("status")
        if status not in ("open", "closed"):
            return self.flash_and_redirect("Invalid status.", "danger", "job.my_jobs")
        self.job_model.set_status(job_id, self.get_current_user_id(), status)
        word = "reopened" if status == "open" else "closed"
        return self.flash_and_redirect(f"Job {word}.", "success", "job.my_jobs")

    def delete_job(self, job_id):
        self.job_model.delete_owned(job_id, self.get_current_user_id())
        return self.flash_and_redirect("Job deleted.", "success", "job.my_jobs")

    # ── Helpers ─────────────────────────────────────────────

    def _check(self, form):
        """Return an error message, or None if the form is fine."""
        if not form["title"] or not form["description"] or not form["location"]:
            return "Title, description and location are required."
        if len(form["title"]) > 150:
            return "Title must be under 150 characters."
        if len(form["description"]) > 5000:
            return "Description must be under 5000 characters."
        if len(form["location"]) > 100:
            return "Location must be under 100 characters."
        if form["job_type"] not in Job.JOB_TYPES:
            return "Please choose a job type."
        years = form["experience_required"] or "0"
        if not years.isdigit() or int(years) > 50:
            return "Experience must be a whole number from 0 to 50."
        if len(form["education"]) > 100:
            return "Education must be under 100 characters."
        if len(form["skills_required"]) > 255:
            return "Skills must be under 255 characters."
        if len(form["salary_range"]) > 60:
            return "Salary range must be under 60 characters."
        return None

    def _clean(self, form):
        data = {key: (form[key] or None) for key in FORM_KEYS}
        data["experience_required"] = int(form["experience_required"] or 0)
        return data
