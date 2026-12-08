from flask import Flask

from app.routes.auth.auth import auth_bp
from app.routes.candidate_profile import candidate_profile_bp
from app.routes.company_profile import company_profile_bp
from app.routes.job_routes import JobRoutes


def register_routes(app: Flask):
    app.register_blueprint(auth_bp)
    app.register_blueprint(candidate_profile_bp)
    app.register_blueprint(company_profile_bp)
    app.register_blueprint(JobRoutes().register())
