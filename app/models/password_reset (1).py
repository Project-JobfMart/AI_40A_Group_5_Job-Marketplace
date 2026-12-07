import hashlib
import re
import secrets

import config
from app.models.base_model import BaseModel

# Simple, deliberately strict shape check. Real proof of ownership is the email link.
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PasswordReset(BaseModel):
    """Reset tokens. The raw token is NEVER stored, only its SHA-256 hash."""

    # ---------- pure rules (no database needed, easy to unit test) ----------
    @staticmethod
    def is_valid_email(email):
        return bool(email) and len(email) <= 150 and bool(EMAIL_PATTERN.match(email))

    @staticmethod
    def validate_password(password, confirm):
        """Return an error message, or None when the password is acceptable."""
        if not password:
            return "Please enter a new password."
        if len(password) < config.MIN_PASSWORD_LENGTH:
            return f"Password must be at least {config.MIN_PASSWORD_LENGTH} characters."
        if len(password) > config.MAX_PASSWORD_LENGTH:
            return f"Password must be at most {config.MAX_PASSWORD_LENGTH} characters."
        if password != confirm:
            return "Passwords do not match."
        return None

    @staticmethod
    def generate_token():
        return secrets.token_urlsafe(32)  # 256 bits of randomness

    @staticmethod
    def hash_token(token):
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    # ---------- database operations ----------
    def create_for_user(self, user_id):
        """Make a new token for the user and return the RAW token (for the email)."""
        # Only the newest link works: remove the user's older unused tokens.
        self.db.execute(
            "DELETE FROM password_resets WHERE user_id = %s AND used_at IS NULL",
            (user_id,),
        )
        token = self.generate_token()
        self.db.execute(
            "INSERT INTO password_resets (user_id, token_hash, expires_at) "
            "VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL %s MINUTE))",
            (user_id, self.hash_token(token), config.RESET_TOKEN_MINUTES),
        )
        return token

    def find_valid(self, token):
        """Return the token row if it is unused and not expired, else None."""
        return self.db.fetch_one(
            "SELECT id, user_id FROM password_resets "
            "WHERE token_hash = %s AND used_at IS NULL AND expires_at > NOW()",
            (self.hash_token(token),),
        )

    def consume(self, token):
        """Use the token ONCE. Returns user_id, or None if it was not valid.

        One UPDATE does the check and the marking together, so two requests
        with the same token cannot both succeed.
        """
        token_hash = self.hash_token(token)
        changed = self.db.execute(
            "UPDATE password_resets SET used_at = NOW() "
            "WHERE token_hash = %s AND used_at IS NULL AND expires_at > NOW()",
            (token_hash,),
        )
        if changed != 1:
            return None
        row = self.db.fetch_one(
            "SELECT user_id FROM password_resets WHERE token_hash = %s", (token_hash,)
        )
        return row["user_id"] if row else None
