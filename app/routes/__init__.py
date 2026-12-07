from flask import Flask

from app.routes.auth import auth_bp
from app.routes.auth.verification import verification_bp
from app.routes.dashboard import dashboard_bp
from app.routes.errors import register_error_handlers
from app.routes.main import main_bp
from app.routes.skills import skills_bp
from app.routes.company import company_profile_bp
from app.routes.candidate_profile import candidate_profile_bp


def register_routes(app: Flask):
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(verification_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(skills_bp)
    app.register_blueprint(company_profile_bp)
    app.register_blueprint(candidate_profile_bp)
    register_error_handlers(app)
