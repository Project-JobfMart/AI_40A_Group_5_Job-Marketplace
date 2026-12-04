from functools import wraps

from flask import abort, jsonify, redirect, request, session, url_for


VALID_ROLES = {"job_seeker", "employer", "administrator"}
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

    normalized = role.strip().lower()
    normalized = normalized.replace("-", "_").replace(" ", "_")
    normalized = ROLE_ALIASES.get(normalized, normalized)
    return normalized if normalized in VALID_ROLES else None


def current_role():
    return normalize_role(session.get("role"))


def get_role_menu(role):
    role = normalize_role(role)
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
    return menus.get(role, [])


def forbidden_response():
    if request.path.startswith("/api/") or "application/json" in request.headers.get(
        "Accept", ""
    ):
        return jsonify(error="Forbidden", message="Your role cannot access this resource"), 403
    abort(403)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles):
    allowed = {normalize_role(role) for role in allowed_roles}
    allowed.discard(None)

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            role = current_role()
            if role not in allowed:
                return forbidden_response()
            return view(*args, **kwargs)

        return wrapped

    return decorator
