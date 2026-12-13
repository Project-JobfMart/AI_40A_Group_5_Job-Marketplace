from flask import Blueprint, jsonify, request, session


class CVRoutes:
    def __init__(self, controller):
        self.controller = controller
        self.blueprint = Blueprint("cv", __name__)
        self.blueprint.add_url_rule(
            "/api/cv", "upload", self.upload, methods=["POST"]
        )

    def upload(self):
        user_id = session.get("user_id")
        if not user_id:
            return jsonify(error="Login required"), 401
        body, status = self.controller.upload(user_id, request.files.get("cv"))
        return jsonify(body), status
