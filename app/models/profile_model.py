"""Candidate profile, skills, company profile, and CV path model (Stories 7, 8, 9, 13)."""

import json
from typing import Any, Dict, List, Optional

from app.database import Database
from app.models.base_model import BaseModel


class ProfileModel(BaseModel):
    """Manages candidate_profiles, skills, candidate_skills, and companies."""

    table_name = "candidate_profiles"

    def __init__(self, db: Database) -> None:
        super().__init__(db)

    @staticmethod
    def _parse_preferences(raw: Any) -> Dict[str, Any]:
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str) and raw.strip():
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
        return {"job_types": [], "min_salary_npr": 0, "remote_preferred": False}

    def get_candidate_profile(self, user_id: int) -> Optional[Dict[str, Any]]:
        try:
            row = self.db.fetch_one(
                """
                SELECT u.id AS user_id, u.name, u.email,
                       cp.headline, cp.education, cp.experience_years, cp.location,
                       cp.preferences_json, cp.cv_filename, cp.cv_path, cp.photo_path,
                       cp.updated_at
                FROM users u
                LEFT JOIN candidate_profiles cp ON cp.user_id = u.id
                WHERE u.id = %s
                """,
                (int(user_id),),
            )
        except Exception as exc:
            if "photo_path" not in str(exc):
                raise
            row = self.db.fetch_one(
                """
                SELECT u.id AS user_id, u.name, u.email,
                       cp.headline, cp.education, cp.experience_years, cp.location,
                       cp.preferences_json, cp.cv_filename, cp.cv_path,
                       cp.updated_at
                FROM users u
                LEFT JOIN candidate_profiles cp ON cp.user_id = u.id
                WHERE u.id = %s
                """,
                (int(user_id),),
            )
            if row is not None:
                row["photo_path"] = None
        if not row:
            return None
        row["preferences"] = self._parse_preferences(row.get("preferences_json"))
        row["education"] = row.get("education") or "Bachelors"
        row["experience_years"] = int(row.get("experience_years") or 0)
        row["location"] = row.get("location") or "Kathmandu"
        row["headline"] = row.get("headline") or ""
        return row

    def upsert_candidate_profile(
        self,
        user_id: int,
        headline: str,
        education: str,
        experience_years: int,
        location: str,
        preferences: Dict[str, Any],
    ) -> int:
        prefs_json = json.dumps(preferences or {})
        return self.db.execute(
            """
            INSERT INTO candidate_profiles
                (user_id, headline, education, experience_years, location, preferences_json)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                headline = VALUES(headline),
                education = VALUES(education),
                experience_years = VALUES(experience_years),
                location = VALUES(location),
                preferences_json = VALUES(preferences_json)
            """,
            (
                int(user_id),
                headline.strip()[:200],
                education.strip()[:60],
                max(0, int(experience_years)),
                location.strip()[:100],
                prefs_json,
            ),
        )

    def update_cv_path(self, user_id: int, cv_filename: str, cv_path: str) -> int:
        existing = self.db.fetch_one(
            "SELECT user_id FROM candidate_profiles WHERE user_id = %s",
            (int(user_id),),
        )
        if not existing:
            self.upsert_candidate_profile(
                user_id=int(user_id),
                headline="",
                education="Bachelors",
                experience_years=0,
                location="Kathmandu",
                preferences={"job_types": [], "min_salary_npr": 0, "remote_preferred": False},
            )
        return self.db.execute(
            "UPDATE candidate_profiles SET cv_filename = %s, cv_path = %s WHERE user_id = %s",
            (cv_filename, cv_path, int(user_id)),
        )

    def update_photo_path(self, user_id: int, photo_path: str) -> int:
        existing = self.db.fetch_one(
            "SELECT user_id FROM candidate_profiles WHERE user_id = %s",
            (int(user_id),),
        )
        if not existing:
            self.upsert_candidate_profile(
                user_id=int(user_id),
                headline="",
                education="Bachelors",
                experience_years=0,
                location="Kathmandu",
                preferences={"job_types": [], "min_salary_npr": 0, "remote_preferred": False},
            )
        return self.db.execute(
            "UPDATE candidate_profiles SET photo_path = %s WHERE user_id = %s",
            (photo_path, int(user_id)),
        )

    def update_company_logo(self, owner_id: int, logo_path: str) -> int:
        return self.db.execute(
            "UPDATE companies SET logo_path = %s WHERE owner_id = %s",
            (logo_path, int(owner_id)),
        )

    def get_candidate_skills(self, user_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT s.id, s.name, s.category, s.taxonomy_code, cs.level
            FROM candidate_skills cs
            JOIN skills s ON s.id = cs.skill_id
            WHERE cs.user_id = %s
            ORDER BY s.name ASC
            """,
            (int(user_id),),
        )

    def get_or_create_skill(
        self,
        name: str,
        category: str = "Technical",
        taxonomy_code: str = "",
    ) -> int:
        clean_name = " ".join((name or "").strip().split())
        existing = self.db.fetch_one(
            "SELECT id FROM skills WHERE LOWER(name) = LOWER(%s)",
            (clean_name,),
        )
        if existing:
            return int(existing["id"])
        return self.db.execute(
            "INSERT INTO skills (name, category, taxonomy_code) VALUES (%s, %s, %s)",
            (clean_name[:100], category[:80], taxonomy_code[:64]),
        )

    def add_candidate_skill(self, user_id: int, skill_name: str, level: str = "Intermediate") -> int:
        skill_id = self.get_or_create_skill(skill_name)
        valid_level = level if level in {"Beginner", "Intermediate", "Advanced"} else "Intermediate"
        existing = self.db.fetch_one(
            "SELECT skill_id FROM candidate_skills WHERE user_id = %s AND skill_id = %s",
            (int(user_id), skill_id),
        )
        if existing:
            return 0  # Already present; duplicate ignored/flagged cleanly
        self.db.execute(
            "INSERT INTO candidate_skills (user_id, skill_id, level) VALUES (%s, %s, %s)",
            (int(user_id), skill_id, valid_level),
        )
        return skill_id

    def remove_candidate_skill(self, user_id: int, skill_id: int) -> int:
        return self.db.execute(
            "DELETE FROM candidate_skills WHERE user_id = %s AND skill_id = %s",
            (int(user_id), int(skill_id)),
        )

    def list_all_skills(self) -> List[Dict[str, Any]]:
        return self.db.fetch_all("SELECT id, name, category, taxonomy_code FROM skills ORDER BY name ASC")

    def get_company_by_owner(self, owner_id: int) -> Optional[Dict[str, Any]]:
        return self.db.fetch_one(
            "SELECT id, owner_id, name, description, location, website, industry, company_size, logo_path, created_at "
            "FROM companies WHERE owner_id = %s",
            (int(owner_id),),
        )

    def get_company_by_id(self, company_id: int) -> Optional[Dict[str, Any]]:
        return self.db.fetch_one(
            "SELECT id, owner_id, name, description, location, website, industry, company_size, logo_path, verified, created_at "
            "FROM companies WHERE id = %s",
            (int(company_id),),
        )

    def upsert_company(
        self,
        owner_id: int,
        name: str,
        description: str,
        location: str,
        website: str = "",
        industry: str = "",
        company_size: str = "",
    ) -> int:
        existing = self.get_company_by_owner(owner_id)
        if existing:
            # A renamed company has to be verified again
            if existing["name"] != name.strip():
                self.db.execute(
                    "UPDATE companies SET verified = 0 WHERE id = %s", (int(existing["id"]),)
                )
            self.db.execute(
                """
                UPDATE companies
                SET name = %s, description = %s, location = %s, website = %s,
                    industry = %s, company_size = %s
                WHERE owner_id = %s
                """,
                (
                    name.strip(), description.strip(), location.strip(), website.strip(),
                    industry.strip(), company_size.strip(), int(owner_id),
                ),
            )
            return int(existing["id"])
        return self.db.execute(
            """
            INSERT INTO companies
                (owner_id, name, description, location, website, industry, company_size)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                int(owner_id), name.strip(), description.strip(), location.strip(),
                website.strip(), industry.strip(), company_size.strip(),
            ),
        )