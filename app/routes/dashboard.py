from flask import Blueprint, redirect, url_for

from app.auth import current_role, login_required

dashboard_bp = Blueprint("dashboard", __name__)


def _redirect_for_role():
    if current_role() == "employer":
        return redirect(url_for("job.my_jobs"))
    return redirect(url_for("job.browse_jobs"))


@dashboard_bp.route("/dashboard")
@login_required
def root():
    return _redirect_for_role()


@dashboard_bp.route("/dashboard/job-seeker")
@login_required
def job_seeker_dashboard():
    return _redirect_for_role()


@dashboard_bp.route("/dashboard/employer")
@login_required
def employer_dashboard():
    return _redirect_for_role()


@dashboard_bp.route("/dashboard/administrator")
@login_required
def administrator_dashboard():
    return _redirect_for_role()
