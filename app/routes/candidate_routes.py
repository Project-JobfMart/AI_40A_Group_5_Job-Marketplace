"""Candidate routes: profile (#7) and skills (#8). Candidates only (#5)."""
from flask import Blueprint

from app.auth import candidate_required
from app.controllers.candidate_controller import CandidateController


class CandidateRoutes:
    def __init__(self):
        self.bp = Blueprint("candidate", __name__)
        self.controller = CandidateController()

    def register(self):
        c = self.controller
        self.bp.route("/profile", methods=["GET", "POST"])(candidate_required(c.profile))
        self.bp.route("/skills")(candidate_required(c.skills))
        self.bp.route("/skills/add", methods=["POST"])(candidate_required(c.add_skill))
        self.bp.route("/skills/delete/<int:skill_id>", methods=["POST"])(candidate_required(c.delete_skill))
        self.bp.route("/cv", methods=["GET", "POST"])(candidate_required(c.cv))
        self.bp.route("/cv/download")(candidate_required(c.download_cv))
        return self.bp
