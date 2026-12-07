from flask import Blueprint

from app.controllers.job_controller import JobController


class JobRoutes:
    def __init__(self):
        self.bp = Blueprint("jobs", __name__)
        self.controller = JobController()

    def register(self):
        # PUBLIC routes: anyone can browse jobs without logging in
        self.bp.route("/jobs")(self.controller.browse)
        self.bp.route("/jobs/<int:job_id>")(self.controller.detail)
        return self.bp
