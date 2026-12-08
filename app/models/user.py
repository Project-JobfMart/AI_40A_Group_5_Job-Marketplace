from werkzeug.security import check_password_hash, generate_password_hash

from app.models.base_model import BaseModel


class User(BaseModel):
    table_name = "users"

    @classmethod
    def find_by_email(cls, email):
        # %s placeholder = parameterized query (prevents SQL injection)
        return cls._fetch_one("SELECT * FROM users WHERE email = %s", (email,))

    @classmethod
    def find_by_id(cls, user_id):
        return cls._fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))

    @classmethod
    def email_exists(cls, email):
        return cls.find_by_email(email) is not None

    @classmethod
    def create(cls, name, email, password, role, company_name=None):
        """Insert a new, unverified user. The password is hashed here, never stored as plain text."""
        cls._execute(
            "INSERT INTO users (name, email, password, role, company_name, is_verified) "
            "VALUES (%s, %s, %s, %s, %s, 0)",
            (name, email, generate_password_hash(password), role, company_name),
        )

    @classmethod
    def update_name(cls, user_id, name):
        """Change the display name for exactly one user (used by candidate profile)."""
        cls._execute("UPDATE users SET name = %s WHERE id = %s", (name, user_id))

    @classmethod
    def update_password(cls, user_id, new_password):
        """Store a new hashed password for exactly one user."""
        cls._execute(
            "UPDATE users SET password = %s WHERE id = %s",
            (generate_password_hash(new_password), user_id),
        )

    @staticmethod
    def check_password(user_row, password):
        return check_password_hash(user_row["password"], password)