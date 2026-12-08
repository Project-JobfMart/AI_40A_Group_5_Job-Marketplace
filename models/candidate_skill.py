"""CandidateSkill model (table: candidate_skills) - User Story #8."""
from app.models.base_model import BaseModel


class CandidateSkill(BaseModel):
    table_name = "candidate_skills"
    LEVELS = ("Beginner", "Intermediate", "Advanced")

    def find_for_user(self, user_id):
        return self.db.fetch_all(
            "SELECT * FROM candidate_skills WHERE user_id = %s ORDER BY skill", (user_id,)
        )

    def count_for_user(self, user_id):
        row = self.db.fetch_one(
            "SELECT COUNT(*) AS total FROM candidate_skills WHERE user_id = %s", (user_id,)
        )
        return row["total"]

    def add(self, user_id, skill, level):
        """Add a skill; adding the same skill again just changes its level."""
        existing = self.db.fetch_one(
            "SELECT id FROM candidate_skills WHERE user_id = %s AND skill = %s",
            (user_id, skill),
        )
        if existing:
            self.db.execute(
                "UPDATE candidate_skills SET level = %s WHERE id = %s", (level, existing["id"])
            )
            return False  # updated, not new
        self.db.execute(
            "INSERT INTO candidate_skills (user_id, skill, level) VALUES (%s, %s, %s)",
            (user_id, skill, level),
        )
        return True

    def delete_for_user(self, skill_id, user_id):
        """Delete only if the skill belongs to this user."""
        self.db.execute(
            "DELETE FROM candidate_skills WHERE id = %s AND user_id = %s", (skill_id, user_id)
        )
