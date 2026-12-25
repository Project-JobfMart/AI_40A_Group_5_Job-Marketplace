"""Database operations for job reports."""

import math

from app.models.base_model import BaseModel


REPORT_REASONS = (
    "Fake or misleading job",
    "Fake employer or company",
    "Employer requesting payment or registration fees",
    "Scam or fraudulent activity",
    "Misleading salary or job description",
    "Discriminatory or inappropriate content",
    "Other",
)

REPORT_STATUSES = ("pending", "investigating", "resolved", "dismissed")


class JobReportModel(BaseModel):
    table_name = "job_reports"

    PER_PAGE = 20

    def find_pending(self, job_id: int, reporter_id: int):
        return self.db.fetch_one(
            """
            SELECT id, status
            FROM job_reports
            WHERE job_id = %s AND reporter_id = %s
              AND status IN ('pending', 'investigating')
            LIMIT 1
            """,
            (int(job_id), int(reporter_id)),
        )

    def find_by_job_and_reporter(self, job_id: int, reporter_id: int):
        return self.db.fetch_one(
            """
            SELECT id, status, reason, created_at
            FROM job_reports
            WHERE job_id = %s AND reporter_id = %s
            ORDER BY created_at DESC, id DESC
            LIMIT 1
            """,
            (int(job_id), int(reporter_id)),
        )

    def create(self, job_id: int, employer_id: int, reporter_id: int,
               reason: str, description: str, evidence_url: str = "") -> int:
        return int(self.db.execute(
            """
            INSERT INTO job_reports
                (job_id, employer_id, reporter_id, reason, description, evidence_url)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                int(job_id),
                int(employer_id),
                int(reporter_id),
                reason,
                description,
                evidence_url or "",
            ),
        ))

    @staticmethod
    def _where(status="", reason="", q=""):
        clauses, params = [], []
        if status in REPORT_STATUSES:
            clauses.append("jr.status = %s")
            params.append(status)
        if reason in REPORT_REASONS:
            clauses.append("jr.reason = %s")
            params.append(reason)
        if q:
            escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            like = f"%{escaped}%"
            clauses.append(
                "(j.title LIKE %s OR c.name LIKE %s OR ru.name LIKE %s "
                "OR ru.email LIKE %s OR eu.name LIKE %s OR eu.email LIKE %s)"
            )
            params.extend([like] * 6)
        sql = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return sql, params

    def stats(self):
        row = self.db.fetch_one(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(status = 'pending'), 0) AS pending,
                   COALESCE(SUM(status = 'investigating'), 0) AS investigating,
                   COALESCE(SUM(status = 'resolved'), 0) AS resolved,
                   COALESCE(SUM(status = 'dismissed'), 0) AS dismissed
            FROM job_reports
            """,
            (),
        ) or {}
        return {
            key: int(row.get(key) or 0)
            for key in ("total", "pending", "investigating", "resolved", "dismissed")
        }

    def count(self, status="", reason="", q=""):
        where, params = self._where(status, reason, q)
        row = self.db.fetch_one(
            """
            SELECT COUNT(*) AS n
            FROM job_reports jr
            JOIN jobs j ON j.id = jr.job_id
            JOIN companies c ON c.id = j.company_id
            JOIN users ru ON ru.id = jr.reporter_id
            JOIN users eu ON eu.id = jr.employer_id
            """ + where,
            tuple(params),
        )
        return int(row["n"]) if row else 0

    def search(self, limit, offset, status="", reason="", q=""):
        where, params = self._where(status, reason, q)
        return self.db.fetch_all(
            """
            SELECT jr.id, jr.job_id, jr.employer_id, jr.reporter_id,
                   jr.reason, jr.description, jr.evidence_url, jr.status,
                   jr.admin_notes, jr.reviewed_by, jr.created_at, jr.updated_at,
                   j.title AS job_title, j.status AS job_status,
                   c.name AS company_name, c.website AS company_website,
                   ru.name AS reporter_name, ru.email AS reporter_email,
                   eu.name AS employer_name, eu.email AS employer_email
            FROM job_reports jr
            JOIN jobs j ON j.id = jr.job_id
            JOIN companies c ON c.id = j.company_id
            JOIN users ru ON ru.id = jr.reporter_id
            JOIN users eu ON eu.id = jr.employer_id
            """ + where +
            " ORDER BY jr.created_at DESC, jr.id DESC LIMIT %s OFFSET %s",
            tuple(params) + (int(limit), int(offset)),
        )

    def find_detail(self, report_id: int):
        return self.db.fetch_one(
            """
            SELECT jr.id, jr.job_id, jr.employer_id, jr.reporter_id,
                   jr.reason, jr.description, jr.evidence_url, jr.status,
                   jr.admin_notes, jr.reviewed_by, jr.created_at, jr.updated_at,
                   j.title AS job_title, j.description AS job_description,
                   j.status AS job_status, j.location AS job_location,
                   c.id AS company_id, c.name AS company_name,
                   c.website AS company_website, c.verified AS company_verified,
                   ru.name AS reporter_name, ru.email AS reporter_email,
                   eu.name AS employer_name, eu.email AS employer_email,
                   au.name AS reviewer_name, au.email AS reviewer_email
            FROM job_reports jr
            JOIN jobs j ON j.id = jr.job_id
            JOIN companies c ON c.id = j.company_id
            JOIN users ru ON ru.id = jr.reporter_id
            JOIN users eu ON eu.id = jr.employer_id
            LEFT JOIN users au ON au.id = jr.reviewed_by
            WHERE jr.id = %s
            """,
            (int(report_id),),
        )

    def update_review(self, report_id: int, status: str,
                      admin_notes: str, reviewed_by: int) -> int:
        if status not in REPORT_STATUSES:
            return 0
        return int(self.db.execute(
            """
            UPDATE job_reports
            SET status = %s, admin_notes = %s, reviewed_by = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (status, admin_notes.strip(), int(reviewed_by), int(report_id)),
        ))
