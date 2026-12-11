"""Job model (table: jobs) - User Stories #10, #11 and #12."""
from app.models.base_model import BaseModel

_FIELDS = ("title", "description", "location", "job_type", "experience_required",
           "education", "skills_required", "salary_range")


class Job(BaseModel):
    table_name = "jobs"
    JOB_TYPES = ("Full-time", "Part-time", "Contract", "Internship", "Remote")
    EXPERIENCE_LEVELS = ("Entry", "Mid", "Senior")
    EXPERIENCE_RANGES = {"Entry": (0, 2), "Mid": (3, 5), "Senior": (6, None)}

    # ── Post a Job (#10) ────────────────────────────────────

    def create(self, employer_id, data):
        return self.db.execute(
            "INSERT INTO jobs (employer_id, title, description, location, job_type, "
            "experience_required, education, skills_required, salary_range) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (employer_id,) + tuple(data[f] for f in _FIELDS),
        )

    # ── Manage Postings (#11): always filtered by employer_id ──

    def find_by_employer(self, employer_id):
        return self.db.fetch_all(
            "SELECT * FROM jobs WHERE employer_id = %s ORDER BY created_at DESC, id DESC",
            (employer_id,),
        )

    def find_owned(self, job_id, employer_id):
        return self.db.fetch_one(
            "SELECT * FROM jobs WHERE id = %s AND employer_id = %s", (job_id, employer_id)
        )

    def count_for_employer(self, employer_id, status):
        row = self.db.fetch_one(
            "SELECT COUNT(*) AS total FROM jobs WHERE employer_id = %s AND status = %s",
            (employer_id, status),
        )
        return row["total"]

    def update_owned(self, job_id, employer_id, data):
        self.db.execute(
            "UPDATE jobs SET title = %s, description = %s, location = %s, job_type = %s, "
            "experience_required = %s, education = %s, skills_required = %s, "
            "salary_range = %s WHERE id = %s AND employer_id = %s",
            tuple(data[f] for f in _FIELDS) + (job_id, employer_id),
        )

    def set_status(self, job_id, employer_id, status):
        self.db.execute(
            "UPDATE jobs SET status = %s WHERE id = %s AND employer_id = %s",
            (status, job_id, employer_id),
        )

    def delete_owned(self, job_id, employer_id):
        self.db.execute(
            "DELETE FROM jobs WHERE id = %s AND employer_id = %s", (job_id, employer_id)
        )

    # ── Browse Jobs (#12) ───────────────────────────────────

    @staticmethod
    def _like(text):
        """Turn user text into a LIKE pattern (a typed % or _ is not a wildcard)."""
        text = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{text}%"

    def search_open(
        self, keyword="", location="", job_type="", page=1, per_page=10,
        experience_level="",
    ):
        """Return (rows, total) of OPEN jobs matching the filters."""
        where = ["j.status = 'open'"]
        params = []
        if keyword:
            where.append("(j.title LIKE %s OR j.description LIKE %s OR j.skills_required LIKE %s)")
            params += [self._like(keyword)] * 3
        if location:
            where.append("j.location LIKE %s")
            params.append(self._like(location))
        if job_type:
            where.append("j.job_type = %s")
            params.append(job_type)
        experience_range = self.EXPERIENCE_RANGES.get(experience_level)
        if experience_range:
            minimum, maximum = experience_range
            if maximum is None:
                where.append("j.experience_required >= %s")
                params.append(minimum)
            else:
                where.append("j.experience_required BETWEEN %s AND %s")
                params.extend((minimum, maximum))
        where_sql = " AND ".join(where)

        total = self.db.fetch_one(
            f"SELECT COUNT(*) AS total FROM jobs j WHERE {where_sql}", tuple(params)
        )["total"]
        rows = self.db.fetch_all(
            "SELECT j.*, c.company_name FROM jobs j "
            "LEFT JOIN company_profiles c ON c.user_id = j.employer_id "
            f"WHERE {where_sql} ORDER BY j.created_at DESC, j.id DESC LIMIT %s OFFSET %s",
            tuple(params) + (per_page, (page - 1) * per_page),
        )
        return rows, total

    def find_detail(self, job_id):
        """One job with its company info (open jobs, or the employer's own)."""
        return self.db.fetch_one(
            "SELECT j.*, c.company_name, c.industry, c.company_size, c.website, "
            "c.location AS company_location, c.description AS company_description "
            "FROM jobs j LEFT JOIN company_profiles c ON c.user_id = j.employer_id "
            "WHERE j.id = %s",
            (job_id,),
        )
