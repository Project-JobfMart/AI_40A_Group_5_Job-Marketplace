"""Pure rules for job applications (no Flask, no database) so they can be unit tested."""
import math

STATUSES = ("submitted", "in_review", "shortlisted", "interview", "rejected", "hired")
STATUS_LABELS = {"submitted": "Submitted", "in_review": "In review", "shortlisted": "Shortlisted",
                 "interview": "Interview", "rejected": "Rejected", "hired": "Hired"}
STATUS_ICONS = {"submitted": "\u25cf", "in_review": "\u25d4", "shortlisted": "\u2605",
                "interview": "\u260e", "rejected": "\u2715", "hired": "\u2714"}
MAX_NOTE = 1000


def validate_cover_note(raw):
    """Return (clean_note_or_None, error_message_or_None). Empty note is allowed."""
    if raw is None:
        return None, None
    if not isinstance(raw, str):
        return None, "Cover note must be text."
    note = raw.strip()
    if len(note) > MAX_NOTE:
        return None, f"Cover note must be {MAX_NOTE} characters or fewer."
    return (note or None), None


def status_filter(value):
    """Only known statuses are accepted as a filter; anything else means 'all'."""
    return value if value in STATUSES else ""


def confirmation_message(title, company):
    return f"Application submitted for {title} at {company}."


def parse_page(value):
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        return 1


def total_pages(total, per_page):
    return max(1, math.ceil(total / per_page)) if per_page > 0 else 1
