"""Candidate routes: profile (#7). Candidates only (#5)."""
from flask import Blueprint

from app.auth import candidate_required
from app.controllers.candidate_profile_controller import CandidateProfileController


class CandidateRoutes:
    def __init__(self):
        self.bp = Blueprint("candidate", __name__)
        self.controller = CandidateProfileController()

    def register(self):
        self.bp.route("/profile", methods=["GET", "POST"])(
            candidate_required(self.controller.profile))
        return self.bp

candidate_profile_bp = CandidateRoutes().register()