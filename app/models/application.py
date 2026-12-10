
""""
Every query joins `jobs` and filters on jobs.employer_id, so even if a
controller forgets to check ownership, one employer can never read another
employer's applicants (defence in depth).
"""
import pymysql

from app.models.base_model import BaseModel

# MySQL error codes that mean "that column/table does not exist (yet)".
_ERR_UNKNOWN_COLUMN = 1054
_ERR_NO_SUCH_TABLE = 1146


class Application(BaseModel):
    table_name = "applications"

    # ── List: User Story #15, criteria 2 and 4 ──────────────

    def find_applicants_for_job(self, job_id, employer_id):
        """Applicants of ONE job, newest first - only if the job belongs to employer_id.

        Returns name, application date and status plus a little profile info.
        Email and phone are NOT selected here: the list page does not need them.
        """
        return self.db.fetch_all(
            "SELECT a.id AS application_id, a.job_id, a.candidate_id, a.status, "
            "a.applied_at, u.name AS candidate_name, cp.headline, cp.location "
            "FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "JOIN users u ON u.id = a.candidate_id "
            "LEFT JOIN candidate_profiles cp ON cp.user_id = a.candidate_id "
            "WHERE a.job_id = %s AND j.employer_id = %s "
            "ORDER BY a.applied_at DESC, a.id DESC",
            (job_id, employer_id),
        )

    # ── Detail: User Story #15, criterion 3 ─────────────────

    def find_applicant(self, application_id, job_id, employer_id):
        """ONE application, only if it belongs to job_id AND job_id belongs to employer_id."""
        return self.db.fetch_one(
            "SELECT a.id AS application_id, a.job_id, a.candidate_id, a.status, "
            "a.applied_at, u.name AS candidate_name, u.email AS candidate_email "
            "FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "JOIN users u ON u.id = a.candidate_id "
            "WHERE a.id = %s AND a.job_id = %s AND j.employer_id = %s",
            (application_id, job_id, employer_id),
        )

    def find_cv(self, candidate_id):
        """CV file info for a candidate, or None.

        PROPOSED contract with User Story #13 (CV Uploads, Rachana Bhusal):
        candidate_profiles.cv_filename       - name of the stored file (no folders)
        candidate_profiles.cv_original_name  - the name the candidate uploaded
        If those columns do not exist yet, we return None ("no CV") instead of
        crashing, so this story keeps working before CV Uploads is merged.
        """
        try:
            row = self.db.fetch_one(
                "SELECT cv_filename, cv_original_name FROM candidate_profiles "
                "WHERE user_id = %s",
                (candidate_id,),
            )
        except pymysql.err.OperationalError as error:
            if error.args and error.args[0] in (_ERR_UNKNOWN_COLUMN, _ERR_NO_SUCH_TABLE):
                return None
            raise
        if not row or not row.get("cv_filename"):
            return None
        return row
