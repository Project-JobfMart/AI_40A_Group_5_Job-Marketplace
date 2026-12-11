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
        return self.bp
