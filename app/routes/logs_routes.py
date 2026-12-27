import csv
import io

from flask import (
    Blueprint,
    Response,
    current_app,
    render_template,
    request,
)

from app.controllers.auth_controller import role_required
from app.controllers.logs_controller import LogsController


class LogsRouter:

    def __init__(self):
        self.blueprint = Blueprint(
            "logs",
            __name__,
            url_prefix="/admin/logs"
        )

        self._register_routes()

    def _ctrl(self):
        return LogsController(
            current_app.extensions["db"]
        )

    def _register_routes(self):

        self.blueprint.add_url_rule(
            "",
            view_func=self.index,
            methods=["GET"]
        )

        self.blueprint.add_url_rule(
            "/export",
            view_func=self.export,
            methods=["GET"]
        )

    @role_required("admin")
    def index(self):

        return render_template(
            "admin/logs.html",
            admin_active="logs",
            **self._ctrl().logs_data(
                request.args.get("user", ""),
                request.args.get("date", ""),
            )
        )

    @role_required("admin")
    def export(self):

        logs = self._ctrl().logs_data(
            request.args.get("user", ""),
            request.args.get("date", ""),
        )["logs"]

        buffer = io.StringIO()
        writer = csv.writer(buffer)

        writer.writerow([
            "Timestamp",
            "Admin Email",
            "Action",
            "Target",
            "Details"
        ])

        for row in logs:
            writer.writerow([
                row["created_at"],
                row["actor_email"],
                row["action"],
                row["target_label"],
                row["details"]
            ])

        return Response(
            buffer.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                "attachment; filename=audit_logs.csv"
            }
        )