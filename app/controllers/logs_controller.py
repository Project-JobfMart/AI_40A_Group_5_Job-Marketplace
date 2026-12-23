from app.models.logs_model import LogsModel


class LogsController:

    LABELS = {
        "job": ("Job", "J"),
        "application": ("Application", "A"),
        "user": ("User", "U")
    }

    def __init__(self, db):
        self.logs = LogsModel(db)

    def format_target(self, target_type, target_id):

        if target_type in self.LABELS and target_id is not None:
            name, prefix = self.LABELS[target_type]
            return f"{name} #{prefix}-{target_id}"

        return (target_type or "").replace("_", " ").title()

    def logs_data(self):

        logs = self.logs.list_logs(100)

        for row in logs:
            row["target_label"] = self.format_target(
                row["target_type"],
                row.get("target_id")
            )

        return {
            "logs": logs,
            "total_logs": self.logs.count_logs()
        }