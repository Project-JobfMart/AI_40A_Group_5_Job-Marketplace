"""Skill model - User Story 8: Skills Management (AAKASH BARAL).

Each row belongs to exactly one user. Every query that reads or changes a
skill is scoped by ``user_id`` so one user can never touch another user's data.
"""
from app.models.base_model import BaseModel


class Skill(BaseModel):
    table_name = "skills"

    LEVELS = ("beginner", "intermediate", "advanced", "expert")
    MAX_PER_USER = 30

    # app/database.py only creates the `users` table and has separate SQLite and
    # MySQL branches, so the skills table is created here with both variants.
    _SQLITE_DDL = """
        CREATE TABLE IF NOT EXISTS skills (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER      NOT NULL,
            name        VARCHAR(50)  NOT NULL,
            name_key    VARCHAR(50)  NOT NULL,
            level       VARCHAR(20)  NOT NULL DEFAULT 'beginner',
            created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (user_id, name_key)
        )
    """
    _MYSQL_DDL = """
        CREATE TABLE IF NOT EXISTS skills (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     INT          NOT NULL,
            name        VARCHAR(50)  NOT NULL,
            name_key    VARCHAR(50)  NOT NULL,
            level       VARCHAR(20)  NOT NULL DEFAULT 'beginner',
            created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY ux_skills_user_name (user_id, name_key)
        )
    """

    @classmethod
    def ensure_table(cls):
        """Create the skills table if missing (works on SQLite and MySQL)."""
        try:
            cls._execute(cls._SQLITE_DDL)
        except Exception:
            # MySQL rejects AUTOINCREMENT; use the MySQL variant instead.
            cls._execute(cls._MYSQL_DDL)

    @classmethod
    def list_for_user(cls, user_id):
        return cls._fetch_all(
            "SELECT id, name, level FROM skills WHERE user_id = %s ORDER BY name_key",
            (user_id,),
        )

    @classmethod
    def count_for_user(cls, user_id):
        row = cls._fetch_one(
            "SELECT COUNT(*) AS total FROM skills WHERE user_id = %s", (user_id,)
        )
        return int(row["total"]) if row else 0

    @classmethod
    def find_for_user(cls, user_id, skill_id):
        return cls._fetch_one(
            "SELECT id, name, level FROM skills WHERE id = %s AND user_id = %s",
            (skill_id, user_id),
        )

    @classmethod
    def name_taken(cls, user_id, name_key, exclude_id=None):
        if exclude_id is None:
            row = cls._fetch_one(
                "SELECT id FROM skills WHERE user_id = %s AND name_key = %s",
                (user_id, name_key),
            )
        else:
            row = cls._fetch_one(
                "SELECT id FROM skills WHERE user_id = %s AND name_key = %s AND id <> %s",
                (user_id, name_key, exclude_id),
            )
        return row is not None

    @classmethod
    def create(cls, user_id, name, level):
        cls._execute(
            "INSERT INTO skills (user_id, name, name_key, level) VALUES (%s, %s, %s, %s)",
            (user_id, name, name.casefold(), level),
        )

    @classmethod
    def update(cls, user_id, skill_id, name, level):
        cls._execute(
            "UPDATE skills SET name = %s, name_key = %s, level = %s "
            "WHERE id = %s AND user_id = %s",
            (name, name.casefold(), level, skill_id, user_id),
        )

    @classmethod
    def delete(cls, user_id, skill_id):
        cls._execute(
            "DELETE FROM skills WHERE id = %s AND user_id = %s", (skill_id, user_id)
        )
