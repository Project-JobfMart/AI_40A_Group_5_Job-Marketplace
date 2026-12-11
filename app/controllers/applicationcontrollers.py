"""
Application Controller - shortlist / reject applicants and show the status.
"""
from flask import jsonify, render_template, request

from app.controllers.base_controller import BaseController
from app.models.application import Application


class ApplicationController(BaseController):
    ALLOWED = ("Shortlisted", "Rejected")

    @classmethod
    def format_time(cls, value):
        return value.strftime("%d %b %Y, %H:%M") if value else ""

    @classmethod
    def applicants(cls):
        employer_id = cls().get_current_user_id()
        return render_template(
            "application_status/applicants.html",
            applications=Application.for_employer(employer_id),
            format_time=cls.format_time,
        )

    @classmethod
    def my_applications(cls):
        candidate_id = cls().get_current_user_id()
        return render_template(
            "application_status/my_applications.html",
            applications=Application.for_candidate(candidate_id),
            format_time=cls.format_time,
        )

    @classmethod
    def update_status(cls, application_id):
        employer_id = cls().get_current_user_id()
        data = request.get_json(silent=True)
        status = data.get("status") if isinstance(data, dict) else None
        if status not in cls.ALLOWED:
            return jsonify({"error": "Status must be Shortlisted or Rejected."}), 400

        application = Application.find_for_employer(application_id, employer_id)
        if not application:
            return jsonify({"error": "Application not found."}), 404

        if application["status"] != status:
            Application.change_status(application_id, status, employer_id)
            application = Application.find_for_employer(application_id, employer_id)

        return jsonify({
            "status": application["status"],
            "updated_at": cls.format_time(application["status_updated_at"]),
        }), 200