from flask import Blueprint, abort, redirect, render_template, url_for

from app.authz import current_role, login_required, role_required


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def root():
    role = current_role()
    dashboards = {
        "job_seeker": "dashboard.job_seeker_dashboard",
        "employer": "dashboard.employer_dashboard",
        "administrator": "dashboard.administrator_dashboard",
    }
    if role not in dashboards:
        abort(403)
    return redirect(url_for(dashboards[role]))


@dashboard_bp.route("/job-seeker/dashboard")
@role_required("job_seeker")
def job_seeker_dashboard():
    return render_template(
        "role_dashboard.html",
        dashboard_title="Job Seeker Dashboard",
        role="Job Seeker",
    )


@dashboard_bp.route("/employer/dashboard")
@role_required("employer")
def employer_dashboard():
    return render_template(
        "role_dashboard.html",
        dashboard_title="Employer Dashboard",
        role="Employer",
    )


@dashboard_bp.route("/administrator/dashboard")
@role_required("administrator")
def administrator_dashboard():
    return render_template(
        "role_dashboard.html",
        dashboard_title="Administrator Dashboard",
        role="Administrator",
    )
