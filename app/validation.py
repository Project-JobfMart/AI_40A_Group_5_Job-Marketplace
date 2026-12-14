"""Registration rules as pure functions (no Flask, no database) so they are easy to unit test."""
import re

PASSWORD_MIN = 8
PASSWORD_MAX = 128
ROLES = ("candidate", "employer")  # "admin" can never be self-registered

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")

_PASSWORD_TEXT = {
    "length": f"at least {PASSWORD_MIN} characters",
    "max_length": f"no more than {PASSWORD_MAX} characters",
    "uppercase": "an uppercase letter",
    "lowercase": "a lowercase letter",
    "digit": "a number",
    "not_email": "no part of your email address",
}


def password_failures(password, email=""):
    failed = []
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


def password_error_message(failed):
    if not failed:
        return ""
    return "Password needs " + ", ".join(_PASSWORD_TEXT[rule] for rule in failed) + "."


def valid_email_address(email):
    return len(email) <= 254 and bool(_EMAIL_RE.fullmatch(email))


def clean_form(raw):
    """Normalise raw form values: trim, collapse spaces, lower-case the email."""
    return {
        "role": raw.get("role", "").strip(),
        "name": " ".join(raw.get("name", "").split()),
        "company_name": " ".join(raw.get("company_name", "").split()),
        "email": raw.get("email", "").strip().lower(),
        "password": raw.get("password", ""),  # never trimmed
        "confirm_password": raw.get("confirm_password", ""),
        "accepted_terms": raw.get("accepted_terms", "") == "yes",
    }


def validate_registration(data):
    """Return {field: message}. An empty dict means the data is valid."""
    errors = {}
    if data["role"] not in ROLES:
        errors["role"] = "Choose whether you are a job seeker or an employer."
    if not 2 <= len(data["name"]) <= 100:
        errors["name"] = "Enter your full name (2 to 100 characters)."
    if data["role"] == "employer" and not 2 <= len(data["company_name"]) <= 120:
        errors["company_name"] = "Enter your company name (2 to 120 characters)."
    if not valid_email_address(data["email"]):
        errors["email"] = "Enter a valid email address."
    failed = password_failures(data["password"], data["email"])
    if failed:
        errors["password"] = password_error_message(failed)
    if data["confirm_password"] != data["password"]:
        errors["confirm_password"] = "Passwords don't match."
    if not data["accepted_terms"]:
        errors["accepted_terms"] = "Accept the terms to create your account."
    return errors


def validate_password_change(current, new, confirm, email=""):
    """Return {field: message} for the Change Password form. An empty dict means valid."""
    errors = {}
    if not current:
        errors["current_password"] = "Enter your current password."
    failed = password_failures(new, email)
    if failed:
        errors["new_password"] = password_error_message(failed)
    elif current and new == current:
        errors["new_password"] = "Your new password must be different from your current password."
    if confirm != new:
        errors["confirm_new_password"] = "Passwords don't match."
    return errors
