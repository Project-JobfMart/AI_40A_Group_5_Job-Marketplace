from flask import Blueprint, render_template, request

from ..job_filters import JOBS, filter_jobs, get_filter_options

filter_bp = Blueprint("job_filter", __name__)


@filter_bp.route("/jobs/filter", methods=["GET"])
def jobs_filter():
    location = request.args.get("location", "").strip()
    job_type = request.args.get("job_type", "").strip()
    experience_level = request.args.get("experience_level", "").strip()
    keyword = request.args.get("q", "").strip()

    jobs = filter_jobs(JOBS, location, job_type, experience_level, keyword)

    return render_template(
        "jobs_filter.html",
        jobs=jobs,
        total=len(jobs),
        options=get_filter_options(JOBS),
        selected={
            "location": location,
            "job_type": job_type,
            "experience_level": experience_level,
        },
        keyword=keyword,
    )


def register_filter_routes(app):
    if "job_filter" not in app.blueprints:
        app.register_blueprint(filter_bp)
    return app