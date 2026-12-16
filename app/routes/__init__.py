"""OOP Blueprint router exports for Jobmart Nepal."""

from app.routes.admin_routes import AdminRouter
from app.routes.application_routes import ApplicationRouter
from app.routes.auth_routes import AuthRouter
from app.routes.job_routes import JobRouter
from app.routes.matching_routes import MatchingRouter
from app.routes.profile_routes import ProfileRouter

__all__ = [
    "AdminRouter",
    "ApplicationRouter",
    "AuthRouter",
    "JobRouter",
    "MatchingRouter",
    "ProfileRouter",
]
