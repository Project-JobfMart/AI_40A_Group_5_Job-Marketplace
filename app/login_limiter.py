"""Block repeated failed logins (5 wrong passwords within 15 minutes)."""

import time
from threading import Lock

from flask import current_app

MAX_ATTEMPTS = 5
WINDOW_SECONDS = 15 * 60

_lock = Lock()


def _recent(key):
    """Return this key's failures from the last 15 minutes. Call with _lock held."""
    store = current_app.extensions.setdefault("login_failures", {})
    cutoff = time.time() - WINDOW_SECONDS
    times = [t for t in store.get(key, []) if t > cutoff]
    if times:
        store[key] = times
    else:
        store.pop(key, None)
    return times


def is_blocked(key):
    with _lock:
        return len(_recent(key)) >= MAX_ATTEMPTS


def record_failure(key):
    with _lock:
        times = _recent(key) + [time.time()]
        current_app.extensions["login_failures"][key] = times


def clear(key):
    with _lock:
        current_app.extensions.setdefault("login_failures", {}).pop(key, None)