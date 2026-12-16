"""Applications and notifications model (Stories 14, 15, 16, 22, 26)."""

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
    """Manages job applications, status tracking, and user notifications."""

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
        return self.db.execute(
            """
            INSERT INTO applications (job_id, user_id, status, cover_note)
            VALUES (%s, %s, 'Applied', %s)
            """,
            (int(job_id), int(user_id), (cover_note or "").strip()),
        )

    def list_seeker_applications(self, user_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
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

    def list_job_applicants(self, job_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT a.*, u.name AS candidate_name, u.email AS candidate_email,
                   cp.headline, cp.education, cp.experience_years, cp.location,
                   cp.cv_filename, cp.cv_path, cp.preferences_json,
                   ms.total AS match_total, ms.skills AS match_skills,
                   ms.experience AS match_experience, ms.education AS match_education,
                   ms.location AS match_location, ms.preferences AS match_preferences,
                   ms.explanation_json
            FROM applications a
            JOIN users u ON u.id = a.user_id
            LEFT JOIN candidate_profiles cp ON cp.user_id = u.id
            LEFT JOIN match_scores ms ON ms.job_id = a.job_id AND ms.user_id = a.user_id
            WHERE a.job_id = %s
            ORDER BY COALESCE(ms.total, -1) DESC, a.created_at DESC
            """,
            (int(job_id),),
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
        return self.db.execute(
            "UPDATE applications SET status = %s WHERE id = %s",
            (status, int(app_id)),
        )

    def count_company_applicants(self, company_id: int) -> Dict[str, int]:
        row = self.db.fetch_one(
            """
            SELECT
                COUNT(a.id) AS total_applicants,
                SUM(CASE WHEN a.status = 'Shortlisted' THEN 1 ELSE 0 END) AS shortlisted_count,
                SUM(CASE WHEN a.status = 'Interview' THEN 1 ELSE 0 END) AS interview_count
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            WHERE j.company_id = %s
            """,
            (int(company_id),),
        )
        return {
            "total_applicants": int(row["total_applicants"] or 0) if row else 0,
            "shortlisted_count": int(row["shortlisted_count"] or 0) if row else 0,
            "interview_count": int(row["interview_count"] or 0) if row else 0,
        }

    def create_notification(self, user_id: int, message: str, link: str = "") -> int:
        return self.db.execute(
            "INSERT INTO notifications (user_id, message, link, is_read) VALUES (%s, %s, %s, 0)",
            (int(user_id), message.strip()[:255], link.strip()[:255]),
        )

    def list_notifications(self, user_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            "SELECT id, user_id, message, link, is_read, created_at "
            "FROM notifications WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT 50",
            (int(user_id),),
        )

    def mark_notification_read(self, notif_id: int, user_id: int) -> int:
        return self.db.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
            (int(notif_id), int(user_id)),
        )

    def mark_all_notifications_read(self, user_id: int) -> int:
        return self.db.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = %s AND is_read = 0",
            (int(user_id),),
        )
