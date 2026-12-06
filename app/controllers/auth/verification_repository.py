"""Temporary process-local storage for email verification codes."""

import threading


_records = {}
_lock = threading.Lock()


def create_pending_email(email):
    email = email.strip().lower()
    with _lock:
        return _records.setdefault(
            email,
            {
                "email": email,
                "code_hash": None,
                "code_sent_at": None,
                "code_attempts": 0,
                "is_verified": False,
            },
        ).copy()


def find_by_email(email):
    with _lock:
        record = _records.get(email.strip().lower())
        return record.copy() if record else None


def save_code(email, code_hash, sent_at):
    with _lock:
        record = _records[email.strip().lower()]
        record.update(code_hash=code_hash, code_sent_at=sent_at, code_attempts=0)


def add_attempt(email):
    with _lock:
        _records[email.strip().lower()]["code_attempts"] += 1


def mark_verified(email):
    with _lock:
        record = _records[email.strip().lower()]
        record.update(is_verified=True, code_hash=None, code_attempts=0)
