"""Job postings, keyword search, and filters (Stories 10, 11, 12, 17, 18)."""

from typing import Any, Dict, List, Optional, Tuple

from app.database import Database
from app.models.base_model import BaseModel
from app.models.profile_model import ProfileModel
from datetime import datetime, timedelta, timezone

NEPAL_TIME = timezone(timedelta(hours=5, minutes=45))


def today_nepal() -> str:
    return datetime.now(NEPAL_TIME).date().isoformat()


def is_expired(job: Dict[str, Any]) -> bool:
    """True once the last day to apply has passed."""
    deadline = job.get("deadline")
    return bool(deadline) and str(deadline)[:10] < today_nepal()

class JobModel(BaseModel):
    """Handles job postings, skills, and discovery queries."""

    table_name = "jobs"

    def __init__(self, db: Database) -> None:
        super().__init__(db)
        self.profile_model = ProfileModel(db)

    def get_job_skills(self, job_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT s.id, s.name, s.taxonomy_code, js.required
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            WHERE js.job_id = %s
            ORDER BY js.required DESC, s.name ASC
            """,
            (int(job_id),),
        )

    def _attach_skills(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        for job in jobs:
            job["skills"] = self.get_job_skills(int(job["id"]))
        return jobs

    def _sync_job_skills(self, job_id: int, required_skills: List[str], nice_skills: List[str]) -> None:
        self.db.execute("DELETE FROM job_skills WHERE job_id = %s", (int(job_id),))
        seen = set()
        for raw_name in required_skills:
            clean = " ".join((raw_name or "").strip().split())
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                sid = self.profile_model.get_or_create_skill(clean)
                self.db.execute(
                    "INSERT INTO job_skills (job_id, skill_id, required) VALUES (%s, %s, 1)",
                    (int(job_id), sid),
                )
        for raw_name in nice_skills:
            clean = " ".join((raw_name or "").strip().split())
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                sid = self.profile_model.get_or_create_skill(clean)
                self.db.execute(
                    "INSERT INTO job_skills (job_id, skill_id, required) VALUES (%s, %s, 0)",
                    (int(job_id), sid),
                )

    def create_job(
        self,
        company_id: int,
        title: str,
        description: str,
        location: str,
        job_type: str,
        salary: str,
        salary_min_npr: int,
        min_experience: int,
        education: str,
        remote_ok: bool,
        required_skills: List[str],
        nice_skills: Optional[List[str]] = None,
    ) -> int:
        job_id = self.db.execute(
            """
            INSERT INTO jobs
                (company_id, title, description, location, type, salary, salary_min_npr,
                 min_experience, education, remote_ok, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'open')
            """,
            (
                int(company_id),
                title.strip(),
                description.strip(),
                location.strip(),
                job_type,
                salary.strip() or "Negotiable",
                max(0, int(salary_min_npr or 0)),
                max(0, int(min_experience or 0)),
                education.strip() or "Bachelors",
                1 if remote_ok else 0,
            ),
        )
        self._sync_job_skills(job_id, required_skills, nice_skills or [])
        return job_id

    def update_job(
        self,
        job_id: int,
        company_id: int,
        title: str,
        description: str,
        location: str,
        job_type: str,
        salary: str,
        salary_min_npr: int,
        min_experience: int,
        education: str,
        remote_ok: bool,
        required_skills: List[str],
        nice_skills: Optional[List[str]] = None,
    ) -> int:
        affected = self.db.execute(
            """
            UPDATE jobs
            SET title = %s, description = %s, location = %s, type = %s,
                salary = %s, salary_min_npr = %s, min_experience = %s,
                education = %s, remote_ok = %s
            WHERE id = %s AND company_id = %s
            """,
            (
                title.strip(),
                description.strip(),
                location.strip(),
                job_type,
                salary.strip() or "Negotiable",
                max(0, int(salary_min_npr or 0)),
                max(0, int(min_experience or 0)),
                education.strip() or "Bachelors",
                1 if remote_ok else 0,
                int(job_id),
                int(company_id),
            ),
        )
        if affected >= 0:
            self._sync_job_skills(int(job_id), required_skills, nice_skills or [])
        return affected

    def set_job_status(self, job_id: int, company_id: int, status: str) -> int:
        if status not in {"open", "closed"}:
            return 0
        return self.db.execute(
            "UPDATE jobs SET status = %s WHERE id = %s AND company_id = %s",
            (status, int(job_id), int(company_id)),
        )


    def set_deadline(self, job_id: int, company_id: int, deadline: Optional[str]) -> int:
        return self.db.execute(
            "UPDATE jobs SET deadline = %s WHERE id = %s AND company_id = %s",
            (deadline, int(job_id), int(company_id)),
        )

    def delete_job(self, job_id: int, company_id: int) -> int:
        return self.db.execute(
            "DELETE FROM jobs WHERE id = %s AND company_id = %s",
            (int(job_id), int(company_id)),
        )

    def get_job_by_id(self, job_id: int) -> Optional[Dict[str, Any]]:
        row = self.db.fetch_one(
            """
            SELECT j.*, c.name AS company_name, c.description AS company_description,
                   c.location AS company_location, c.website AS company_website,
                   c.industry AS company_industry, c.company_size AS company_size,
                   c.owner_id AS employer_user_id
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE j.id = %s
            """,
            (int(job_id),),
        )
        if not row:
            return None
        row["skills"] = self.get_job_skills(int(row["id"]))
        return row

    def list_company_jobs(self, company_id: int) -> List[Dict[str, Any]]:
        rows = self.db.fetch_all(
            """
            SELECT j.*,
                   (SELECT COUNT(*) FROM applications a WHERE a.job_id = j.id) AS applicant_count
            FROM jobs j
            WHERE j.company_id = %s
            ORDER BY j.created_at DESC, j.id DESC
            """,
            (int(company_id),),
        )
        return self._attach_skills(rows)

    def get_featured_jobs(self, limit: int = 6) -> List[Dict[str, Any]]:
        rows = self.db.fetch_all(
            """
            SELECT j.*, c.name AS company_name, c.location AS company_location,
                   c.verified AS company_verified
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE j.status = 'open' AND (j.deadline IS NULL OR j.deadline >= %s)
            ORDER BY j.created_at DESC, j.id DESC
            LIMIT %s
            """,
            (today_nepal(), int(limit)),
        )
        return self._attach_skills(rows)

    def search_jobs(
        self,
        q: str = "",
        location: str = "",
        job_type: str = "",
        max_experience: Optional[int] = None,
        sort: str = "newest",
        page: int = 1,
        per_page: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Search open jobs by keyword and any combination of supported filters."""
        where_clauses = ["j.status = 'open'", "(j.deadline IS NULL OR j.deadline >= %s)"]
        params: List[Any] = [today_nepal()]

        cleaned_q = (q or "").strip()
        if cleaned_q:
            like = f"%{cleaned_q}%"
            where_clauses.append(
                """(
                    j.title LIKE %s
                    OR c.name LIKE %s
                    OR EXISTS (
                        SELECT 1 FROM job_skills js
                        JOIN skills s ON s.id = js.skill_id
                        WHERE js.job_id = j.id AND s.name LIKE %s
                    )
                )"""
            )
            params.extend([like, like, like])

        if location and location.strip():
            where_clauses.append("LOWER(j.location) = LOWER(%s)")
            params.append(location.strip())

        if job_type and job_type.strip():
            where_clauses.append("j.type = %s")
            params.append(job_type.strip())

        if max_experience is not None:
            where_clauses.append("j.min_experience <= %s")
            params.append(int(max_experience))

        where_sql = " AND ".join(where_clauses)

        count_row = self.db.fetch_one(
            f"""
            SELECT COUNT(*) AS total
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE {where_sql}
            """,
            tuple(params),
        )
        total = int(count_row["total"]) if count_row else 0

        order_map = {
            "newest": "j.created_at DESC, j.id DESC",
            "salary_desc": "j.salary_min_npr DESC, j.created_at DESC",
            "experience_asc": "j.min_experience ASC, j.created_at DESC",
            "title_asc": "j.title ASC",
        }
        order_sql = order_map.get(sort, order_map["newest"])
        try:
            safe_page = max(1, int(page))
            safe_per_page = max(1, min(50, int(per_page)))
        except (TypeError, ValueError):
            safe_page, safe_per_page = 1, 20
        offset = (safe_page - 1) * safe_per_page

        rows = self.db.fetch_all(
            f"""
            SELECT j.*, c.name AS company_name, c.location AS company_location
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE {where_sql}
            ORDER BY {order_sql}
            LIMIT %s OFFSET %s
            """,
            tuple(params + [safe_per_page, offset]),
        )
        return self._attach_skills(rows), total

    def get_saved_job_ids(self, user_id: int) -> List[int]:
        rows = self.db.fetch_all(
            "SELECT job_id FROM saved_jobs WHERE user_id = %s",
            (int(user_id),),
        )
        return [int(row["job_id"]) for row in rows]

    def save_job(self, user_id: int, job_id: int) -> int:
        return self.db.execute(
            "INSERT IGNORE INTO saved_jobs (user_id, job_id) VALUES (%s, %s)",
            (int(user_id), int(job_id)),
        )

    def unsave_job(self, user_id: int, job_id: int) -> int:
        return self.db.execute(
            "DELETE FROM saved_jobs WHERE user_id = %s AND job_id = %s",
            (int(user_id), int(job_id)),
        )

    def list_saved_jobs(self, user_id: int) -> List[Dict[str, Any]]:
        rows = self.db.fetch_all(
            """
            SELECT j.*, c.name AS company_name
            FROM saved_jobs sj
            JOIN jobs j ON j.id = sj.job_id
            JOIN companies c ON c.id = j.company_id
            WHERE sj.user_id = %s
            ORDER BY sj.created_at DESC, sj.id DESC
            """,
            (int(user_id),),
        )
        return self._attach_skills(rows)
