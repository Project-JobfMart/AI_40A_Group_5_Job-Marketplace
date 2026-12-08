from app.models.base_model import BaseModel


class CandidateProfile(BaseModel):
    table_name = "candidate_profiles"

    @classmethod
    def get_by_user(cls, user_id):
        return cls._fetch_one(
            """
            SELECT headline, education, experience, location, preferences
            FROM candidate_profiles
            WHERE user_id = %s
            """,
            (user_id,),
        )

    @classmethod
    def save(cls, user_id, data):
        if cls.get_by_user(user_id):
            cls._execute(
                """
                UPDATE candidate_profiles
                SET headline = %s, education = %s, experience = %s,
                    location = %s, preferences = %s
                WHERE user_id = %s
                """,
                (
                    data["headline"],
                    data["education"],
                    data["experience"],
                    data["location"],
                    data["preferences"],
                    user_id,
                ),
            )
        else:
            cls._execute(
                """
                INSERT INTO candidate_profiles
                    (user_id, headline, education, experience, location, preferences)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    data["headline"],
                    data["education"],
                    data["experience"],
                    data["location"],
                    data["preferences"],
                ),
            )


def get_by_user(user_id):
    return CandidateProfile.get_by_user(user_id)


def save(user_id, data):
    CandidateProfile.save(user_id, data)
