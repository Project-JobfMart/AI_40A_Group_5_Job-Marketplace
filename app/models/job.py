import math

import config
from app.models.base_model import BaseModel

JOB_TYPES = ("full-time", "part-time", "contract", "internship")


class Job(BaseModel):
    """Job model: everything the 'Browse Jobs' story needs (read-only)."""

    # ---------- pure rules (no database needed, easy to unit test) ----------
    @staticmethod
    def clean_page(raw):
        """Turn the ?page= value into a safe number (1 or more)."""
        try:
            page = int(raw)
        except (TypeError, ValueError):
            return 1
        return page if page >= 1 else 1

    @staticmethod
    def clean_job_type(raw):
        """Only a known job type is accepted; anything else means 'no filter'."""
        return raw if raw in JOB_TYPES else ""

    @staticmethod
    def clean_text(raw, max_length=100):
        """Trim a search box value and cap its length ('' when missing)."""
        return (raw or "").strip()[:max_length]

    @staticmethod
    def escape_like(text):
        """Make % and _ normal characters, so the user cannot write wildcards."""
        return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    # ---------- database operations ----------
    def _build_where(self, q, location, job_type, category):
        """Return (sql_where_part, params). Values always go in params, never in the SQL."""
        conditions = ["status = 'open'"]
        params = []
        if q:
            like = "%" + self.escape_like(q) + "%"
            conditions.append("(title LIKE %s OR company LIKE %s OR description LIKE %s)")
            params += [like, like, like]
        if location:
            conditions.append("location LIKE %s")
            params.append("%" + self.escape_like(location) + "%")
        if job_type:
            conditions.append("job_type = %s")
            params.append(job_type)
        if category:
            conditions.append("category = %s")
            params.append(category)
        return " AND ".join(conditions), params

    def search(self, q="", location="", job_type="", category="", page=1,
               per_page=None):
        """Return one page of open jobs (newest first) plus paging info."""
        per_page = per_page or config.JOBS_PER_PAGE
        where, params = self._build_where(q, location, job_type, category)

        total = self.db.fetch_one(
            f"SELECT COUNT(*) AS n FROM jobs WHERE {where}", params
        )["n"]
        pages = max(1, math.ceil(total / per_page))
        page = min(max(1, page), pages)  # a page number too high shows the last page

        jobs = self.db.fetch_all(
            "SELECT id, title, company, location, category, job_type, salary, "
            "description, created_at "
            f"FROM jobs WHERE {where} "
            "ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
            params + [per_page, (page - 1) * per_page],
        )
        return {"jobs": jobs, "total": total, "page": page, "pages": pages}

    def find_open_by_id(self, job_id):
        """One open job, or None (closed jobs are hidden from the public)."""
        return self.db.fetch_one(
            "SELECT id, title, company, location, category, job_type, salary, "
            "description, created_at FROM jobs WHERE id = %s AND status = 'open'",
            (job_id,),
        )

    def list_categories(self):
        rows = self.db.fetch_all(
            "SELECT DISTINCT category FROM jobs WHERE status = 'open' ORDER BY category"
        )
        return [row["category"] for row in rows]

    def create(self, title, company, location, category, description,
               job_type="full-time", salary=None, status="open"):
        # Small helper for tests and the seed script. A future 'Post a job'
        # story owns the real version (validation, employer, ...).
        self.db.execute(
            "INSERT INTO jobs (title, company, location, category, job_type, "
            "salary, description, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (title, company, location, category, job_type, salary, description, status),
        )
