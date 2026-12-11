"""Employer routes for reviewing applicants."""
from flask import Blueprint

from app.auth import employer_required
from app.controllers.applicant_controller import ApplicantController


class ApplicantRoutes:
    def __init__(self):
        self.bp = Blueprint("applicant", __name__)
        self.controller = ApplicantController()

    def register(self):
        controller = self.controller
        self.bp.route("/employer/jobs/<int:job_id>/applicants")(
            employer_required(controller.view_applicants)
        )
        self.bp.route(
            "/employer/jobs/<int:job_id>/applicants/<int:application_id>"
        )(employer_required(controller.view_applicant))
        self.bp.route(
            "/employer/jobs/<int:job_id>/applicants/<int:application_id>/cv"
        )(employer_required(controller.download_cv))
        self.bp.route(
            "/employer/jobs/<int:job_id>/applicants/<int:application_id>/status",
            methods=["POST"],
        )(employer_required(controller.update_status))
        return self.bp
