from app.models.base_model import BaseModel


class CandidateProfile(BaseModel):
    table_name = "candidate_profiles"

    @classmethod
    def get_by_user(cls, user_id):
        return cls._fetch_one(
            """
            SELECT user_id, headline, phone, location, education,
                   experience_years, bio, updated_at
            FROM candidate_profiles
            WHERE user_id = %s
            """,
            (user_id,),
        )

    @classmethod
    def save(cls, user_id, data):
        cls._execute(
            """
            INSERT INTO candidate_profiles
                (user_id, headline, phone, location, education, experience_years, bio)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                headline = VALUES(headline),
                phone = VALUES(phone),
                location = VALUES(location),
                education = VALUES(education),
                experience_years = VALUES(experience_years),
                bio = VALUES(bio)
            """,
            (
                user_id,
                data.get("headline") or None,
                data.get("phone") or None,
                data.get("location") or None,
                data.get("education") or None,
                int(data.get("experience_years") or 0),
                data.get("bio") or None,
            ),
        )

    @classmethod
    def get_cv_by_user(cls, user_id):
        return cls._fetch_one(
            "SELECT cv_filename, cv_original_name, cv_size "
            "FROM candidate_profiles WHERE user_id = %s",
            (user_id,),
        )

    @classmethod
    def save_cv(cls, user_id, filename, original_name, size):
        cls._execute(
            """
            INSERT INTO candidate_profiles
                (user_id, cv_filename, cv_original_name, cv_size)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                cv_filename = VALUES(cv_filename),
                cv_original_name = VALUES(cv_original_name),
                cv_size = VALUES(cv_size)
            """,
            (user_id, filename, original_name, size),
        )


def get_by_user(user_id):
    return CandidateProfile.get_by_user(user_id)


def save(user_id, data):
    CandidateProfile.save(user_id, data)
