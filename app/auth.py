
from functools import wraps

from flask import flash, redirect, session, url_for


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
    return session.get("role")


def role_required(required_role):
    """Allow access only to users with the required role."""

    def decorator(view):

        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))

            if current_role() != required_role:
                return "Access Forbidden", 403

            return view(*args, **kwargs)

        return wrapped

    return decorator
