from functools import wraps

from flask import abort, jsonify, redirect, request, session, url_for


VALID_ROLES = {"job_seeker", "employer", "administrator"}
ROLE_ALIASES = {
    "job seeker": "job_seeker",
    "candidate": "job_seeker",
    "employer": "employer",
    "administrator": "administrator",
    "admin": "administrator",
}


def normalize_role(role):
    if not isinstance(role, str):
        return None

    normalized = role.strip().lower()
    normalized = normalized.replace("-", "_").replace(" ", "_")
    normalized = ROLE_ALIASES.get(normalized, normalized)
    return normalized if normalized in VALID_ROLES else None


def current_role():
    return normalize_role(session.get("role"))


def get_role_menu(role):
    role = normalize_role(role)
    menus = {
        "job_seeker": [
            ("Dashboard", "job_seeker_dashboard"),
            ("Find Jobs", "root"),
            ("Applications", "root"),
            ("Profile", "root"),
        ],
        "employer": [
            ("Dashboard", "employer_dashboard"),
            ("Post a Job", "root"),
            ("Applications", "root"),
            ("Company Profile", "root"),
        ],
        "administrator": [
            ("Dashboard", "administrator_dashboard"),
            ("Users", "root"),
            ("Jobs", "root"),
            ("Reports", "root"),
        ],
    }
    return menus.get(role, [])
