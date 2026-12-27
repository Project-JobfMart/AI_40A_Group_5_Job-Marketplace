"""User & token persistence model (Stories 1-6)."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.database import Database
from app.models.base_model import BaseModel


class UserModel(BaseModel):
    """Handles CRUD for users and single-use verification/reset tokens."""

    table_name = "users"

    def __init__(self, db: Database) -> None:
        super().__init__(db)

    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        clean = (email or "").strip().lower()
        return self.db.fetch_one(
            "SELECT id, name, email, password_hash, role, verified, active, created_at "
            "FROM users WHERE email = %s",
            (clean,),
        )

    def find_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        return self.db.fetch_one(
            "SELECT id, name, email, password_hash, role, verified, active, created_at "
            "FROM users WHERE id = %s",
            (int(user_id),),
        )

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        role: str = "seeker",
        verified: int = 0,
    ) -> int:
        clean_email = email.strip().lower()
        return self.db.execute(
            """
            INSERT INTO users (name, email, password_hash, role, verified, active)
            VALUES (%s, %s, %s, %s, %s, 1)
            """,
            (name.strip(), clean_email, password_hash, role, int(verified)),
        )

    def verify_user(self, user_id: int) -> int:
        return self.db.execute(
            "UPDATE users SET verified = 1 WHERE id = %s",
            (int(user_id),),
        )

    def update_password(self, user_id: int, password_hash: str) -> int:
        return self.db.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (password_hash, int(user_id)),
        )

    def create_token(
        self,
        user_id: int,
        purpose: str,
        token_hash: str,
        expires_at: datetime,
    ) -> int:
        # Invalidate previous unused tokens for the same user & purpose
        self.db.execute(
            "UPDATE tokens SET used_at = NOW() WHERE user_id = %s AND purpose = %s AND used_at IS NULL",
            (int(user_id), purpose),
        )
        return self.db.execute(
            """
            INSERT INTO tokens (user_id, purpose, token_hash, expires_at)
            VALUES (%s, %s, %s, %s)
            """,
            (int(user_id), purpose, token_hash, expires_at.strftime("%Y-%m-%d %H:%M:%S")),
        )
    def has_recent_token(self, user_id: int, purpose: str) -> bool:
        row = self.db.fetch_one(
            "SELECT id FROM tokens WHERE user_id = %s AND purpose = %s "
            "AND created_at > NOW() - INTERVAL 60 SECOND LIMIT 1",
            (int(user_id), purpose),
        )
        return row is not None

    def find_valid_token(self, purpose: str, token_hash: str) -> Optional[Dict[str, Any]]:
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return self.db.fetch_one(
            """
            SELECT id, user_id, purpose, expires_at, used_at
            FROM tokens
            WHERE purpose = %s AND token_hash = %s AND used_at IS NULL AND expires_at >= %s
            ORDER BY id DESC LIMIT 1
            """,
            (purpose, token_hash, now_str),
        )

    def mark_token_used(self, token_id: int) -> int:
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return self.db.execute(
            "UPDATE tokens SET used_at = %s WHERE id = %s",
            (now_str, int(token_id)),
        )
