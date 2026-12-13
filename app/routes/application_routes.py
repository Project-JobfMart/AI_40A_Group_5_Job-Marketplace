"""Application routes: application status."""
from flask import Blueprint

from app.auth import candidate_required, employer_required
from app.controllers.applicationcontrollers import ApplicationController


class ApplicationRoutes:
    def __init__(self):
        self.bp = Blueprint("applications", __name__)
        self.controller = ApplicationController()

    def register(self):
        c = self.controller
        self.bp.route("/employer/applicants")(employer_required(c.applicants))
        self.bp.route("/my-applications")(candidate_required(c.my_applications))
        self.bp.route("/api/applications/<int:application_id>/status", methods=["POST"])(
            employer_required(c.update_status)
        )
from flask import Blueprint

from app.auth import candidate_required
from app.controllers.application import ApplicationController


class ApplicationRoutes:
    def __init__(self, controller=None):
        self.bp = Blueprint("application", __name__)
        self.controller = controller or ApplicationController()

    def register(self):
        c, r = self.controller, self.bp.route
        r("/jobs/<int:job_id>/apply", methods=["POST"])(candidate_required(c.apply))          # form (no-JS)
        r("/applications")(candidate_required(c.my_applications))                              # My Applications page
        r("/api/jobs/<int:job_id>/apply", methods=["POST"])(candidate_required(c.api_apply))  # JSON
        r("/api/applications")(candidate_required(c.api_list))                                 # JSON
        return self.bp
