from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.database import Database
from app.models.base_model import BaseModel


class User(BaseModel):
    table_name = "users"

    @classmethod
    def find_by_email(cls, email):
        return cls._fetch_one("SELECT * FROM users WHERE email = %s", (email.strip().lower(),))

    @classmethod
    def find_by_id(cls, user_id):
        return cls._fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))

    @classmethod
    def email_exists(cls, email):
        return cls.find_by_email(email) is not None

    @classmethod
    def create(cls, name, email, password, role, company_name=None):
        """Create an immediately active account with a securely hashed password."""
        return Database().create_user(
            name.strip(),
            email.strip().lower(),
            generate_password_hash(password),
            role,
            company_name.strip() if company_name else None,
        )

    @classmethod
    def update_name(cls, user_id, name):
        """Change the display name for a user."""
        cls._execute("UPDATE users SET name = %s WHERE id = %s", (name, user_id))

    @classmethod
    def update_password(cls, user_id, new_password):
        """Store a new hashed password for a user."""
        cls._execute(
            "UPDATE users SET password = %s WHERE id = %s",
            (generate_password_hash(new_password), user_id),
        )

    @classmethod
    def set_verify_token(cls, user_id, token):
        cls._execute("UPDATE users SET verify_token = %s WHERE id = %s", (token, user_id))

    @classmethod
    def verify_by_token(cls, token):
        user = cls._fetch_one("SELECT id FROM users WHERE verify_token = %s", (token,))
        if not user:
            return False
        cls._execute(
            "UPDATE users SET email_verified = 1, verify_token = NULL WHERE id = %s",
            (user["id"],),
        )
        return True

    @classmethod
    def set_reset_token(cls, user_id, token, expires_at):
        cls._execute(
            "UPDATE users SET reset_token = %s, reset_expires = %s WHERE id = %s",
            (token, expires_at, user_id),
        )

    @classmethod
    def find_by_reset_token(cls, token):
        user = cls._fetch_one(
            "SELECT * FROM users WHERE reset_token = %s",
            (token,),
        )
        if not user or not user.get("reset_expires"):
            return None
        expires = user["reset_expires"]
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if expires < now:
            return None
        return user

    @classmethod
    def clear_reset_token(cls, user_id):
        cls._execute(
            "UPDATE users SET reset_token = NULL, reset_expires = NULL WHERE id = %s",
            (user_id,),
        )

    @staticmethod
    def check_password(user_row, password):
        return check_password_hash(user_row["password"], password)
