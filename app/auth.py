"""Role normalization & RBAC decorators preserved and unified from GitHub repository."""

from functools import wraps
from typing import Callable, Optional

from flask import flash, g, jsonify, redirect, request, session, url_for

from app.validation import ROLE_ALIASES, VALID_ROLES, normalize_role


def current_role() -> Optional[str]:
    """Return normalized role for current authenticated user or session."""
    user = getattr(g, "current_user", None)
    raw = user.get("role") if user else session.get("role")
    return normalize_role(raw)


def login_required(view_fn: Callable) -> Callable:
    """Protect routes requiring an active authenticated user."""

    @wraps(view_fn)
    def wrapped(*args, **kwargs):
        if not getattr(g, "current_user", None):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        return view_fn(*args, **kwargs)

    return wrapped


def role_required(*required_roles: str) -> Callable:
    """Restrict access to users with one of the allowed roles (Story 5)."""
    allowed = {r for r in (normalize_role(role) for role in required_roles) if r is not None}

    def decorator(view_fn: Callable) -> Callable:
        @wraps(view_fn)
        def wrapped(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.full_path))
            if normalize_role(user.get("role")) not in allowed:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Forbidden: insufficient role permissions."}), 403
                return redirect(url_for("auth.forbidden_notice")), 403
            return view_fn(*args, **kwargs)

        return wrapped

    return decorator


seeker_required = role_required("seeker")
candidate_required = role_required("candidate")
employer_required = role_required("employer")
admin_required = role_required("admin")

__all__ = [
    "ROLE_ALIASES",
    "VALID_ROLES",
    "admin_required",
    "candidate_required",
    "current_role",
    "employer_required",
    "login_required",
    "normalize_role",
    "role_required",
    "seeker_required",
]
