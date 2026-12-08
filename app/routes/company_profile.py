"""Company routes: company profile (#9). Employers only (#5)."""
from flask import Blueprint

from app.auth import employer_required
from app.controllers.company_profile_controller import CompanyController


class CompanyRoutes:
    def __init__(self):
        self.bp = Blueprint("company", __name__)
        self.controller = CompanyController()

    def register(self):
        self.bp.route("/company", methods=["GET", "POST"])(
            employer_required(self.controller.company))
        return self.bp

company_profile_bp = CompanyRoutes().register()
