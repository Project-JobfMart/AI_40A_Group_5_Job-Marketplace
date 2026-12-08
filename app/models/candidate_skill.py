from app.models.base_model import BaseModel


class CandidateSkill(BaseModel):
    table_name = "candidate_skills"
    LEVELS = ("Beginner", "Intermediate", "Advanced")

    def find_by_user(self, user_id):
        return self.db.fetch_all(
            "SELECT id, skill, level FROM candidate_skills WHERE user_id = %s ORDER BY skill ASC",
            (user_id,),
        )

    def count_by_user(self, user_id):
        row = self.db.fetch_one(
            "SELECT COUNT(*) AS total FROM candidate_skills WHERE user_id = %s",
            (user_id,),
        )
        return row["total"] if row else 0

    def add_or_update(self, user_id, skill, level):
        self.db.execute(
            """
            INSERT INTO candidate_skills (user_id, skill, level)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE level = VALUES(level)
            """,
            (user_id, skill, level),
        )

    def delete_owned(self, skill_id, user_id):
        self.db.execute(
            "DELETE FROM candidate_skills WHERE id = %s AND user_id = %s",
            (skill_id, user_id),
        )
