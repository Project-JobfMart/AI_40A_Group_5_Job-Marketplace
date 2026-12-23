"""OOP Blueprint router registration for Jobmart Nepal (fixes GitHub app/routes/__init__.py)."""

from app.routes.admin_routes import AdminRouter
from app.routes.application_routes import ApplicationRouter
from app.routes.auth_routes import AuthRouter
from app.routes.job_routes import JobRouter
from app.routes.logs_routes import LogsRouter
from app.routes.matching_routes import MatchingRouter
from app.routes.profile_routes import ProfileRouter

__all__ = [
    "AdminRouter",
    "ApplicationRouter",
    "AuthRouter",
    "JobRouter",
    "LogsRouter",
    "MatchingRouter",
    "ProfileRouter",
    "register_routes",
]


def register_routes(app) -> None:
    """Register every OOP domain Blueprint cleanly onto the Flask app."""
    for router in (
        AuthRouter(),
        ProfileRouter(),
        JobRouter(),
        ApplicationRouter(),
        AdminRouter(),
        MatchingRouter(),
        LogsRouter(),
    ):
        app.register_blueprint(router.blueprint)