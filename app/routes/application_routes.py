from flask import Blueprint

from app.auth import candidate_required
from app.controllers.application import ApplicationController


class ApplicationRoutes:
    def __init__(self, controller=None):
        self.bp = Blueprint("application", __name__)
        self.controller = controller or ApplicationController()

    def register(self):
        c, r = self.controller, self.bp.route
        r("/jobs/<int:job_id>/apply", methods=["POST"])(candidate_required(c.apply))          # form (no-JS)
        r("/applications")(candidate_required(c.my_applications))                              # My Applications page
        r("/api/jobs/<int:job_id>/apply", methods=["POST"])(candidate_required(c.api_apply))  # JSON
        r("/api/applications")(candidate_required(c.api_list))                                 # JSON
        return self.bp
