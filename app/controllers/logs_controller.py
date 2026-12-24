from app.models.logs_model import LogsModel


class LogsController:

    def __init__(self, db):
        self.logs = LogsModel(db)

    def logs_data(self):

        logs = self.logs.list_logs(100)

        for row in logs:
            kind = "User" if "user" in row["action"] else "Job"
            row["target_label"] = f"{kind} #{row['target']}"

        return {
            "logs": logs,
            "total_logs": self.logs.count_logs()
        }