from flask import Blueprint, jsonify, request


class SearchRoutes:
    def __init__(self, controller):
        self.controller = controller
        self.blueprint = Blueprint("search", __name__)
        self.blueprint.add_url_rule("/api/jobs/search", "search", self.search)

    def search(self):
        body, status = self.controller.search(
            request.args.get("q"), request.args.get("page", 1, type=int)
        )
        return jsonify(body), status
