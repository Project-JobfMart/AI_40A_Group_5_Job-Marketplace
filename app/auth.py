from functools import wraps

from flask import flash, redirect, session, url_for


def login_required(view):
    """Protect a route. The Login story must set session["user_id"] (course convention)."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped
