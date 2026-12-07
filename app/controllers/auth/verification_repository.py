"""Persistence helpers for one-time email verification and password reset codes."""

from app.database import Database


def find_code_for_email(email, purpose):
    db = Database()
    try:
        return db.fetch_one(
            """
            SELECT u.id AS user_id, u.email, u.is_verified,
                   c.code_hash, c.sent_at, c.expires_at, c.attempts
            FROM users u
            LEFT JOIN auth_codes c
                ON c.user_id = u.id AND c.purpose = %s
            WHERE u.email = %s
            """,
            (purpose, email.strip().lower()),
        )
    finally:
        db.close()


def save_code(user_id, purpose, code_hash, sent_at, expires_at):
    db = Database()
    try:
        if db.is_sqlite:
            query = """
                INSERT INTO auth_codes
                    (user_id, purpose, code_hash, sent_at, expires_at, attempts)
                VALUES (%s, %s, %s, %s, %s, 0)
                ON CONFLICT(user_id, purpose) DO UPDATE SET
                    code_hash = excluded.code_hash,
                    sent_at = excluded.sent_at,
                    expires_at = excluded.expires_at,
                    attempts = 0
            """
        else:
            query = """
                INSERT INTO auth_codes
                    (user_id, purpose, code_hash, sent_at, expires_at, attempts)
                VALUES (%s, %s, %s, %s, %s, 0)
                ON DUPLICATE KEY UPDATE
                    code_hash = VALUES(code_hash),
                    sent_at = VALUES(sent_at),
                    expires_at = VALUES(expires_at),
                    attempts = 0
            """
        db.execute(query, (user_id, purpose, code_hash, sent_at, expires_at))
    finally:
        db.close()


def add_attempt(user_id, purpose):
    db = Database()
    try:
        db.execute(
            "UPDATE auth_codes SET attempts = attempts + 1 "
            "WHERE user_id = %s AND purpose = %s",
            (user_id, purpose),
        )
    finally:
        db.close()


def consume_code(user_id, purpose, code_hash):
    db = Database()
    try:
        return db.execute(
            "DELETE FROM auth_codes "
            "WHERE user_id = %s AND purpose = %s AND code_hash = %s",
            (user_id, purpose, code_hash),
        ) == 1
    finally:
        db.close()


def mark_email_verified(user_id):
    db = Database()
    try:
        db.execute("UPDATE users SET is_verified = 1 WHERE id = %s", (user_id,))
    finally:
        db.close()
