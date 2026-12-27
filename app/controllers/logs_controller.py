from app.models.logs_model import LogsModel


class LogsController:

    def __init__(self, db):
        self.logs = LogsModel(db)

    def logs_data(self, user="", date=""):
        user = (user or "").strip()
        date = (date or "").strip()
        logs = self.logs.list_logs(100, user, date)

        for row in logs:
            action = row["action"]
            if "job_report" in action:
                kind = "Report"
            elif "company" in action:
                kind = "Company"
            elif "user" in action:
                kind = "User"
            else:
                kind = "Job"
            row["target_label"] = f"{kind} #{row['target']}"

        return {
            "logs": logs,
            "total_logs": self.logs.count_logs(user, date),
            "filters": {"user": user, "date": date},
        }