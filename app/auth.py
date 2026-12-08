from functools import wraps

from flask import flash, redirect, request, session, url_for


VALID_ROLES = {"job_seeker", "employer", "administrator"}
ROLES = ("job_seeker", "employer", "admin")
ROLE_ALIASES = {
    "job seeker": "job_seeker",
    "candidate": "job_seeker",
    "employer": "employer",
    "administrator": "administrator",
    "admin": "administrator",
}


def normalize_role(role):
    if not isinstance(role, str):
        return None

    normalized = role.strip().lower().replace("-", "_").replace(" ", "_")
    normalized = ROLE_ALIASES.get(normalized, normalized)
    return normalized if normalized in VALID_ROLES else None


def login_required(view):
    """Protect routes that require login."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def current_role():
    """Get the logged-in user's role from the session."""
    return normalize_role(session.get("role"))


def get_role_menu(role):
    menus = {
        "job_seeker": [
            ("Dashboard", "dashboard.job_seeker_dashboard"),
            ("Find Jobs", "dashboard.root"),
            ("Applications", "dashboard.root"),
            ("Profile", "dashboard.root"),
            
        ],
        "employer": [
            ("Dashboard", "dashboard.employer_dashboard"),
            ("Post a Job", "dashboard.root"),
            ("Applications", "dashboard.root"),
            ("Company Profile", "dashboard.root"),
        ],
        "administrator": [
            ("Dashboard", "dashboard.administrator_dashboard"),
            ("Users", "dashboard.root"),
            ("Jobs", "dashboard.root"),
            ("Reports", "dashboard.root"),
        ],
    }
    return menus.get(normalize_role(role), [])


def role_required(*required_roles):
    """Allow access only to users with the required role."""
    allowed_roles = {
        role for role in (normalize_role(r) for r in required_roles)
        if role is not None
    }

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                if request.path.startswith("/api/"):
                    return "Unauthorized", 401
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))

            if current_role() not in allowed_roles:
                return "Access Forbidden", 403

            return view(*args, **kwargs)

        return wrapped

    return decorator


candidate_required = role_required("job_seeker")
employer_required = role_required("employer")