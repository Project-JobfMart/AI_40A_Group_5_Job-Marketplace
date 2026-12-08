"""Company routes: company profile (#9). Employers only (#5)."""
from flask import Blueprint

from app.auth import employer_required
from app.controllers.company_controller import CompanyController


class CompanyRoutes:
    def __init__(self):
        self.bp = Blueprint("company", __name__)
        self.controller = CompanyController()

    def register(self):
        c = self.controller
        self.bp.route("/company", methods=["GET", "POST"])(employer_required(c.company))
        self.bp.route("/api/company-profile", methods=["PUT"])(employer_required(c.api_save))
        return self.bp
