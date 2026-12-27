"""Application submission and status model (Stories 14-16)."""

from typing import Any, Dict, List, Optional

from app.database import Database
from app.models.base_model import BaseModel


VALID_STATUSES = [
    "Applied",
    "Under Review",
    "Shortlisted",
    "Interview",
    "Offered",
    "Rejected",
]


class ApplicationModel(BaseModel):
    """Manages job applications, applicant lists, and status changes."""

    table_name = "applications"

    def __init__(self, db: Database) -> None:
        super().__init__(db)

    def find_by_job_and_user(self, job_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        return self.db.fetch_one(
            "SELECT id, job_id, user_id, status, cover_note, created_at, updated_at "
            "FROM applications WHERE job_id = %s AND user_id = %s",
            (int(job_id), int(user_id)),
        )

    def find_by_id(self, app_id: int) -> Optional[Dict[str, Any]]:
        return self.db.fetch_one(
            """
            SELECT a.*, j.title AS job_title, j.company_id, c.owner_id AS employer_user_id,
                   c.name AS company_name, u.name AS candidate_name, u.email AS candidate_email
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            JOIN companies c ON c.id = j.company_id
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
            """,
            (int(app_id),),
        )

    def create_application(self, job_id: int, user_id: int, cover_note: str) -> int:
        app_id = self.db.execute(
            """
            INSERT INTO applications (job_id, user_id, status, cover_note)
            VALUES (%s, %s, 'Applied', %s)
            """,
            (int(job_id), int(user_id), (cover_note or "").strip()),
        )
        self._record_status_history(app_id, "Applied")
        return app_id

    def list_seeker_applications(self, user_id: int) -> List[Dict[str, Any]]:
        applications = self.db.fetch_all(
            """
            SELECT a.*, j.title AS job_title, j.location AS job_location, j.type AS job_type,
                   j.status AS job_status, c.name AS company_name
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            JOIN companies c ON c.id = j.company_id
            WHERE a.user_id = %s
            ORDER BY a.updated_at DESC, a.id DESC
            """,
            (int(user_id),),
        )
        for application in applications:
            application["status_history"] = self.list_status_history(int(application["id"]))
        return applications

    def list_status_history(self, app_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT status, changed_at
            FROM application_status_history
            WHERE application_id = %s
            ORDER BY changed_at ASC, id ASC
            """,
            (int(app_id),),
        )

    def _record_status_history(self, app_id: int, status: str) -> int:
        return self.db.execute(
            "INSERT INTO application_status_history (application_id, status) VALUES (%s, %s)",
            (int(app_id), status),
        )

    def list_job_applicants(self, job_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT a.*, u.name AS candidate_name, u.email AS candidate_email,
                   cp.headline, cp.education, cp.experience_years, cp.location,
                   cp.cv_filename, cp.cv_path, cp.preferences_json
            FROM applications a
            JOIN users u ON u.id = a.user_id
            LEFT JOIN candidate_profiles cp ON cp.user_id = u.id
            WHERE a.job_id = %s
            ORDER BY a.created_at DESC, a.id DESC
            """,
            (int(job_id),),
        )

    def list_recent_company_applications(
        self, employer_user_id: int, limit: int = 5
    ) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT a.id, a.job_id, a.status, a.created_at,
                   j.title AS job_title, u.name AS candidate_name
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            JOIN companies c ON c.id = j.company_id
            JOIN users u ON u.id = a.user_id
            WHERE c.owner_id = %s
            ORDER BY a.created_at DESC, a.id DESC
            LIMIT %s
            """,
            (int(employer_user_id), int(limit)),
        )

    def has_employer_access_to_candidate(self, employer_user_id: int, candidate_user_id: int) -> bool:
        row = self.db.fetch_one(
            """
            SELECT a.id
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            JOIN companies c ON c.id = j.company_id
            WHERE c.owner_id = %s AND a.user_id = %s
            LIMIT 1
            """,
            (int(employer_user_id), int(candidate_user_id)),
        )
        return row is not None

    def update_status(self, app_id: int, status: str) -> int:
        if status not in VALID_STATUSES:
            return 0
        existing = self.db.fetch_one(
            "SELECT status FROM applications WHERE id = %s",
            (int(app_id),),
        )
        if not existing:
            return 0
        affected = self.db.execute(
            "UPDATE applications SET status = %s WHERE id = %s",
            (status, int(app_id)),
        )
        if affected > 0 and existing["status"] != status:
            self._record_status_history(app_id, status)
        return affected

    
    def schedule_interview(
        self,
        app_id: int,
        interview_date: str,
        interview_time: str,
        interview_type: str,
        interview_location: Optional[str] = None,
        meeting_link: Optional[str] = None,
        interview_instructions: Optional[str] = None,
    ) -> int:
        """Save or reschedule an interview for an application."""

        existing = self.db.fetch_one(
            "SELECT status FROM applications WHERE id = %s",
            (int(app_id),),
        )
        affected = self.db.execute(
            """
            UPDATE applications
            SET status = 'Interview',
                interview_date = %s,
                interview_time = %s,
                interview_type = %s,
                interview_location = %s,
                meeting_link = %s,
                interview_instructions = %s
            WHERE id = %s
            """,
            (
                interview_date,
                interview_time,
                interview_type,
                interview_location,
                meeting_link,
                interview_instructions,
                int(app_id),
            ),
        )
        if affected > 0 and existing and existing["status"] != "Interview":
            self._record_status_history(app_id, "Interview")
        return affected


    def create_notification(self, user_id: int, message: str, link: str = "") -> int:
        return self.db.execute(
            "INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)",
            (int(user_id), message.strip(), link.strip()),
        )

    def list_notifications(self, user_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT id, user_id, message, link, is_read, created_at
            FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            (int(user_id),),
        )

    def mark_notification_read(self, notif_id: int, user_id: int) -> int:
        return self.db.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
            (int(notif_id), int(user_id)),
        )

    def mark_all_notifications_read(self, user_id: int) -> int:
        return self.db.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = %s",
            (int(user_id),),
        )
