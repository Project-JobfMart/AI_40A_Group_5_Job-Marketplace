"""Job routes: browse (#12, any logged-in user), filter (#20), post and manage (#10, #11, employers only)."""
"""Job routes: browse (#12, any logged-in user), post and manage (#10, #11, employers only)."""
from flask import Blueprint

from app.auth import employer_required, login_required
from app.controllers.job_controller import JobController
from app.routes.filter_routes import jobs_filter


class JobRoutes:
    def __init__(self):
        self.bp = Blueprint("job", __name__)
        self.controller = JobController()

    def register(self):
        c = self.controller

        # Any logged-in user
        self.bp.route("/jobs")(login_required(c.browse_jobs))
        self.bp.route("/jobs/filter")(login_required(jobs_filter))
        self.bp.route("/jobs/<int:job_id>")(login_required(c.job_detail))

        # Employers only
        self.bp.route("/employer/jobs")(employer_required(c.my_jobs))
        self.bp.route("/employer/jobs/new", methods=["GET", "POST"])(employer_required(c.create_job))
        self.bp.route("/employer/jobs/edit/<int:job_id>", methods=["GET", "POST"])(
            employer_required(c.edit_job))
        self.bp.route("/employer/jobs/status/<int:job_id>", methods=["POST"])(
            employer_required(c.set_status))
        self.bp.route("/employer/jobs/delete/<int:job_id>", methods=["POST"])(
            employer_required(c.delete_job))
        return self.bp
        return self.bp
