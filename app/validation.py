"""Pure-Python validation and role normalization rules preserved from GitHub repo.

Contains zero Flask or PyMySQL imports so every rule can be unit tested directly.
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple

PASSWORD_MIN = 8
PASSWORD_MAX = 128
MAX_COVER_NOTE = 1000
ALLOWED_SELF_ROLES = ("seeker", "employer")
ALLOWED_CV_EXTENSIONS = {".pdf", ".docx", ".txt"}

VALID_ROLES = {"seeker", "employer", "admin"}
ROLE_ALIASES = {
    "job seeker": "seeker",
    "job_seeker": "seeker",
    "candidate": "seeker",
    "seeker": "seeker",
    "employer": "employer",
    "administrator": "admin",
    "admin": "admin",
}

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
_PASSWORD_TEXT = {
    "length": f"at least {PASSWORD_MIN} characters",
    "max_length": f"no more than {PASSWORD_MAX} characters",
    "uppercase": "an uppercase letter",
    "lowercase": "a lowercase letter",
    "digit": "a number",
    "not_email": "no part of your email address",
}


def normalize_role(role: Optional[str]) -> Optional[str]:
    """Normalize role aliases ('candidate'/'job_seeker' -> 'seeker', 'administrator' -> 'admin')."""
    if not isinstance(role, str):
        return None
    normalized = role.strip().lower().replace("-", "_").replace(" ", "_")
    normalized = ROLE_ALIASES.get(normalized, normalized)
    return normalized if normalized in VALID_ROLES else None


def password_failures(password: str, email: str = "") -> List[str]:
    """Return a list of rule keys failed by password."""
    failed: List[str] = []
    if len(password) < PASSWORD_MIN:
        failed.append("length")
    if len(password) > PASSWORD_MAX:
        failed.append("max_length")
    if not re.search(r"[A-Z]", password):
        failed.append("uppercase")
    if not re.search(r"[a-z]", password):
        failed.append("lowercase")
    if not re.search(r"\d", password):
        failed.append("digit")
    local = email.split("@", 1)[0].lower() if "@" in email else ""
    if len(local) >= 3 and local in password.lower():
        failed.append("not_email")
    return failed


def password_error_message(failed: List[str]) -> str:
    if not failed:
        return ""
    return "Password needs " + ", ".join(_PASSWORD_TEXT[rule] for rule in failed) + "."


def valid_email_address(email: str) -> bool:
    return bool(email) and len(email) <= 254 and bool(_EMAIL_RE.fullmatch(email.strip()))


def clean_form(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize raw registration form values without trimming passwords."""
    return {
        "role": normalize_role(raw.get("role")) or "",
        "name": " ".join((raw.get("name") or "").split()),
        "company_name": " ".join((raw.get("company_name") or "").split()),
        "email": (raw.get("email") or "").strip().lower(),
        "password": raw.get("password") or "",
        "confirm_password": raw.get("confirm_password") or "",
    }


def validate_registration(form: Dict[str, Any]) -> Dict[str, str]:
    """Validate normalized registration payload and return field -> error map."""
    errors: Dict[str, str] = {}
    if form.get("role") not in ALLOWED_SELF_ROLES:
        errors["role"] = "Please select Job Seeker or Employer."
    if len(form.get("name", "")) < 2:
        errors["name"] = "Full name must be at least 2 characters."
    if not valid_email_address(form.get("email", "")):
        errors["email"] = "Enter a valid email address."
    pw_fails = password_failures(form.get("password", ""), form.get("email", ""))
    if pw_fails:
        errors["password"] = password_error_message(pw_fails)
    if form.get("confirm_password") and form["password"] != form.get("confirm_password"):
        errors["confirm_password"] = "Passwords do not match."
    return errors


def validate_cover_note(raw: Any) -> Tuple[Optional[str], Optional[str]]:
    """Return (clean_note_or_none, error_or_none) for Story 14 applications."""
    if raw is None:
        return None, None
    if not isinstance(raw, str):
        return None, "Cover note must be text."
    note = raw.strip()
    if len(note) > MAX_COVER_NOTE:
        return None, f"Cover note must be {MAX_COVER_NOTE} characters or fewer."
    return (note or None), None


def validate_cv_extension(filename: str) -> Tuple[bool, str]:
    """Check allowed CV file extensions for Story 13."""
    ext = os.path.splitext((filename or "").strip())[1].lower()
    if ext not in ALLOWED_CV_EXTENSIONS:
        return False, "Only PDF, DOCX, or TXT files are allowed."
    return True, ext.lstrip(".")
