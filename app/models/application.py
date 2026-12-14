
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
from app.models.base_model import BaseModel

from app.application_rules import STATUSES, STATUS_LABELS
from app.models.base_model import BaseModel

APPLICATIONS_DDL = """CREATE TABLE IF NOT EXISTS applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  job_id INT NOT NULL,
  candidate_id INT NOT NULL,
  cover_note VARCHAR(1000) NULL,
  status ENUM('submitted','in_review','shortlisted','interview','rejected','hired') NOT NULL DEFAULT 'submitted',
  applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_application (job_id, candidate_id),
  INDEX idx_candidate_status (candidate_id, status),
  CONSTRAINT fk_app_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
  CONSTRAINT fk_app_candidate FOREIGN KEY (candidate_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""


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
    @classmethod
    def for_employer(cls, employer_id):
        return cls._fetch_all(
            "SELECT a.id, a.status, a.applied_at, a.status_updated_at, "
            "u.name AS applicant_name, j.title AS job_title "
            "FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "JOIN users u ON u.id = a.candidate_id "
            "WHERE j.employer_id = %s ORDER BY a.applied_at DESC",
            (employer_id,),
        )

    @classmethod
    def for_candidate(cls, candidate_id):
        return cls._fetch_all(
            "SELECT a.id, a.status, a.applied_at, a.status_updated_at, "
            "j.title AS job_title, c.company_name "
            "FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "LEFT JOIN company_profiles c ON c.user_id = j.employer_id "
            "WHERE a.candidate_id = %s ORDER BY a.applied_at DESC",
            (candidate_id,),
        )

    @classmethod
    def find_for_employer(cls, application_id, employer_id):
        # The employer_id check stops one employer changing another's applicants
        return cls._fetch_one(
            "SELECT a.id, a.status, a.status_updated_at FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "WHERE a.id = %s AND j.employer_id = %s",
            (application_id, employer_id),
        )

    @classmethod
    def change_status(cls, application_id, status, user_id):
        cls().db.update_application_status(application_id, status, user_id)
    def ensure_table(self):
        """Idempotent. Call after the `users` and `jobs` tables exist."""
        self.db.execute(APPLICATIONS_DDL)

    def job_for_apply(self, job_id):
        return self.db.fetch_one(
            "SELECT j.id, j.title, j.status, COALESCE(c.company_name, 'Company') AS company_name "
            "FROM jobs j LEFT JOIN company_profiles c ON c.user_id = j.employer_id WHERE j.id = %s", (job_id,))

    def create(self, job_id, candidate_id, cover_note):
        """Insert one application. A duplicate raises pymysql IntegrityError (code 1062): the UNIQUE key is the guard."""
        return self.db.execute(
            "INSERT INTO applications (job_id, candidate_id, cover_note) VALUES (%s, %s, %s)",
            (job_id, candidate_id, cover_note))[0]

    def find_for_candidate_job(self, candidate_id, job_id):
        return self.db.fetch_one(
            "SELECT id, job_id, status, cover_note, applied_at, updated_at FROM applications "
            "WHERE candidate_id = %s AND job_id = %s", (candidate_id, job_id))

    def counts_by_status(self, candidate_id):
        rows = self.db.fetch_all("SELECT status, COUNT(*) AS c FROM applications WHERE candidate_id = %s GROUP BY status",
                                 (candidate_id,))
        counts = {s: 0 for s in STATUSES}
        for r in rows:
            counts[r["status"]] = r["c"]
        return counts

    def list_for_candidate(self, candidate_id, status="", page=1, per_page=10):
        where, params = "a.candidate_id = %s", [candidate_id]
        if status in STATUSES:
            where += " AND a.status = %s"
            params.append(status)
        total = self.db.fetch_one("SELECT COUNT(*) AS c FROM applications a WHERE " + where, tuple(params))["c"]
        rows = self.db.fetch_all(
            "SELECT a.id, a.job_id, a.status, a.applied_at, a.updated_at, j.title, j.location, j.status AS job_status, "
            "COALESCE(c.company_name, 'Company') AS company_name FROM applications a "
            "JOIN jobs j ON j.id = a.job_id LEFT JOIN company_profiles c ON c.user_id = j.employer_id "
            "WHERE " + where + " ORDER BY a.applied_at DESC, a.id DESC LIMIT %s OFFSET %s",
            (*params, per_page, (page - 1) * per_page))
        return rows, total

    def recent_for_candidate(self, candidate_id, limit=4):
        return self.list_for_candidate(candidate_id, "", 1, limit)[0]


def serialize(row):
    """Row -> JSON-safe dict."""
    if not row:
        return None
    out = {k: (v.isoformat(sep=" ") if hasattr(v, "isoformat") else v) for k, v in row.items() if k != "cover_note"}
    out["status_label"] = STATUS_LABELS.get(row.get("status"), row.get("status"))
    return out
