"""One-line integration for User Story #14.  In create_app(), just before `return app`:

    from app.applications_feature import init_app as init_applications
    init_applications(app, init_db)
"""
from flask import session


def init_app(app, init_db=True):
    from app.controllers.application import ApplicationController
    from app.routes.application_routes import ApplicationRoutes

    controller = ApplicationController()
    if init_db:
        controller.apps.ensure_table()  # users + jobs must already exist
    app.register_blueprint(ApplicationRoutes(controller).register())

    @app.context_processor
    def _application_helpers():
        def application_for(job_id):
            """The logged-in job seeker's application for this job, or None (used by the Apply widget)."""
            if session.get("role") != "candidate":
                return None
            return controller.apps.find_for_candidate_job(session["user_id"], job_id)
        return {"application_for": application_for}

    @app.template_filter("app_date")
    def app_date(value):
        return value.strftime("%d %b %Y") if value else ""
