from app.models.base_model import BaseModel


class CompanyProfile(BaseModel):
    table_name = "company_profiles"
    SIZES = ("1-10", "11-50", "51-200", "201-500", "500+")

    @classmethod
    def find_by_user(cls, user_id):
        return cls._fetch_one(
            """
            SELECT user_id,
                   company_name,
                   company_name AS name,
                   industry,
                   company_size,
                   company_size AS size,
                   website,
                   location,
                   description
            FROM company_profiles
            WHERE user_id = %s
            """,
            (user_id,),
        )

    @classmethod
    def upsert(cls, user_id, data):
        company_name = (data.get("name") or data.get("company_name") or "").strip()
        company_size = (data.get("size") or data.get("company_size") or "").strip() or None
        cls._execute(
            """
            INSERT INTO company_profiles
                (user_id, company_name, industry, company_size, website, location, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                company_name = VALUES(company_name),
                industry = VALUES(industry),
                company_size = VALUES(company_size),
                website = VALUES(website),
                location = VALUES(location),
                description = VALUES(description)
            """,
            (
                user_id,
                company_name,
                (data.get("industry") or "").strip() or None,
                company_size,
                (data.get("website") or "").strip() or None,
                (data.get("location") or "").strip() or None,
                (data.get("description") or "").strip() or None,
            ),
        )


def get_by_user(user_id):
    return CompanyProfile.find_by_user(user_id)


def save(user_id, data):
    CompanyProfile.upsert(user_id, data)
