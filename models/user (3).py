"""
User model (table: users).
Covers: Registration, Email Verification, Login, Reset Password,
Change Password.
"""
import hashlib
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

import config
from app.models.base_model import BaseModel


def _hash_token(token):
    """Only the hash of a token is stored, so a leaked database cannot be used."""
    return hashlib.sha256(token.encode()).hexdigest()


class User(BaseModel):
    table_name = "users"

    def __init__(self, name=None, email=None, password=None, role="candidate"):
        super().__init__()
        self.id = None
        self.name = name
        self.email = email.strip().lower() if email else email
        self.role = role
        self.email_verified = False
        self.verify_token = None  # the raw token, only set right after save()
        self.password_hash = generate_password_hash(password) if password else None

    @classmethod
    def from_db(cls, row):
        """Build a User object from a database row."""
        user = cls(name=row["name"], email=row["email"], role=row["role"])
        user.id = row["id"]
        user.password_hash = row["password"]
        user.email_verified = bool(row["email_verified"])
        return user

    # ── Passwords ───────────────────────────────────────────

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def update_password(self, user_id, new_password):
        """Save a new password and cancel any pending reset link."""
        hashed = generate_password_hash(new_password)  # local variable: safe if shared
        self.db.execute(
            "UPDATE users SET password = %s, reset_token = NULL, reset_expires = NULL "
            "WHERE id = %s",
            (hashed, user_id),
        )

    # ── Registration ────────────────────────────────────────

    def email_exists(self, exclude_id=None):
        if exclude_id:
            row = self.db.fetch_one(
                "SELECT id FROM users WHERE email = %s AND id != %s", (self.email, exclude_id)
            )
        else:
            row = self.db.fetch_one("SELECT id FROM users WHERE email = %s", (self.email,))
        return row is not None

    def save(self):
        """Insert a new, unverified user. self.verify_token holds the raw token."""
        self.verify_token = secrets.token_urlsafe(32)
        self.id = self.db.execute(
            "INSERT INTO users (name, email, password, role, email_verified, verify_token) "
            "VALUES (%s, %s, %s, %s, 0, %s)",
            (self.name, self.email, self.password_hash, self.role,
             _hash_token(self.verify_token)),
        )
        return self.id

    def update_name(self, user_id, name):
        self.db.execute("UPDATE users SET name = %s WHERE id = %s", (name, user_id))

    # ── Email verification ──────────────────────────────────

    def verify_email(self, token):
        """Mark the user verified if the token matches. Returns True/False."""
        row = self.db.fetch_one(
            "SELECT id FROM users WHERE verify_token = %s", (_hash_token(token),)
        )
        if not row:
            return False
        self.db.execute(
            "UPDATE users SET email_verified = 1, verify_token = NULL WHERE id = %s",
            (row["id"],),
        )
        return True

    def new_verify_token(self, email):
        """Make a fresh token for an UNVERIFIED account. Returns the raw token or None."""
        row = self.db.fetch_one(
            "SELECT id FROM users WHERE email = %s AND email_verified = 0",
            (email.strip().lower(),),
        )
        if not row:
            return None
        token = secrets.token_urlsafe(32)
        self.db.execute(
            "UPDATE users SET verify_token = %s WHERE id = %s", (_hash_token(token), row["id"])
        )
        return token

    # ── Password reset ──────────────────────────────────────

    def new_reset_token(self, email):
        """Make a reset token valid for config.RESET_TOKEN_HOURS. Returns it or None."""
        row = self.db.fetch_one("SELECT id FROM users WHERE email = %s", (email.strip().lower(),))
        if not row:
            return None
        token = secrets.token_urlsafe(32)
        self.db.execute(
            "UPDATE users SET reset_token = %s, "
            "reset_expires = DATE_ADD(NOW(), INTERVAL %s HOUR) WHERE id = %s",
            (_hash_token(token), config.RESET_TOKEN_HOURS, row["id"]),
        )
        return token

    def find_by_reset_token(self, token):
        """Return the user row if the reset token is valid and not expired."""
        return self.db.fetch_one(
            "SELECT * FROM users WHERE reset_token = %s AND reset_expires > NOW()",
            (_hash_token(token),),
        )
