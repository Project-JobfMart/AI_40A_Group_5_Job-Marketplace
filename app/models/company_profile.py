"""Database access for company profiles.  Connect these two functions to your database.

Run this once in MySQL to create the table (change `users(id)` if your
users table or its primary key is named differently):

    CREATE TABLE company_profiles (
        user_id     INT PRIMARY KEY,
        name        VARCHAR(100) NOT NULL,
        industry    VARCHAR(100) NOT NULL,
        size        VARCHAR(20)  NOT NULL,
        location    VARCHAR(150) NOT NULL,
        website     VARCHAR(255) NOT NULL DEFAULT '',
        description TEXT         NOT NULL,
        updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
"""

from app.models.base_model import BaseModel


class CompanyProfile(BaseModel):
    table_name = "company_profiles"

    @classmethod
    def find_by_user(cls, user_id):
        return cls._fetch_one(
            """
            SELECT name, industry, size, location, website, description
            FROM company_profiles
            WHERE user_id = %s
            """,
            (user_id,),
        )

    @classmethod
    def upsert(cls, user_id, data):
        cls._execute(
            """
            INSERT INTO company_profiles
                (user_id, name, industry, size, location, website, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                name = VALUES(name),
                industry = VALUES(industry),
                size = VALUES(size),
                location = VALUES(location),
                website = VALUES(website),
                description = VALUES(description)
            """,
            (
                user_id,
                data["name"],
                data["industry"],
                data["size"],
                data["location"],
                data["website"],
                data["description"],
            ),
        )


def get_by_user(user_id):
    """Return a dict with name, industry, size, location, website and
    description for this employer, or None if they have no profile yet."""
    return CompanyProfile.find_by_user(user_id)


def save(user_id, data):
    """Create the row, or update it if the employer already has one
    (INSERT ... ON DUPLICATE KEY UPDATE), then commit.
    `data` has name, industry, size, location, website and description.
    Always use %s placeholders, never build the SQL with string formatting."""
    CompanyProfile.upsert(user_id, data)
