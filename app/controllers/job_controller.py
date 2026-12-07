from flask import abort, render_template, request

from app.controllers.base_controller import BaseController
from app.models.job import JOB_TYPES, Job


class JobController(BaseController):
    """Browse Jobs: a public list with search, filters and paging, plus a detail page."""

    def browse(self):
        """GET /jobs?q=&location=&job_type=&category=&page="""
        q = Job.clean_text(request.args.get("q"))
        location = Job.clean_text(request.args.get("location"))
        category = Job.clean_text(request.args.get("category"), 80)
        job_type = Job.clean_job_type(request.args.get("job_type"))
        page = Job.clean_page(request.args.get("page"))

        job_model = Job()
        try:
            result = job_model.search(q, location, job_type, category, page)
            categories = job_model.list_categories()
        finally:
            job_model.close()

        # Only the filters that are filled in; used to keep them in the page links.
        filters = {k: v for k, v in (("q", q), ("location", location),
                                     ("job_type", job_type), ("category", category)) if v}
        return render_template(
            "browse_jobs.html",
            jobs=result["jobs"], total=result["total"],
            page=result["page"], pages=result["pages"],
            filters=filters, q=q, location=location,
            selected_type=job_type, selected_category=category,
            job_types=JOB_TYPES, categories=categories,
        )

    def detail(self, job_id):
        """GET /jobs/<id>: one open job, 404 when it does not exist or is closed."""
        job_model = Job()
        try:
            job = job_model.find_open_by_id(job_id)
        finally:
            job_model.close()
        if not job:
            abort(404)
        return render_template("job_detail.html", job=job)
