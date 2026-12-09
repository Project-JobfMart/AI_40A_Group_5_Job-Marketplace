from flask import Flask

from app.routes.auth_routes import AuthRoutes
from app.routes.candidate_routes import CandidateRoutes
from app.routes.company_routes import CompanyRoutes
from app.routes.job_routes import JobRoutes


def register_routes(app: Flask):
    for routes in (AuthRoutes(), CandidateRoutes(), CompanyRoutes(), JobRoutes()):
        app.register_blueprint(routes.register())
