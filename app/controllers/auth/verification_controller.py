import os
import secrets
import smtplib
import time
from email.message import EmailMessage

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

from . import verification_repository as repo

CODE_LIFETIME = 10 * 60
RESEND_WAIT = 30
MAX_ATTEMPTS = 5
EMAIL_VERIFICATION = "email_verification"
PASSWORD_RESET = "password_reset"


def send_email(to, code, purpose):
    mail_server = os.environ.get("MAIL_SERVER")
    mail_username = os.environ.get("MAIL_USERNAME")
    mail_password = os.environ.get("MAIL_PASSWORD")

    if not mail_server:
        if current_app.debug:
            current_app.logger.warning(
                "Development %s code for %s: %s", purpose, to, code
            )
            return True
        current_app.logger.error("MAIL_SERVER is not configured")
        return False
    if not mail_username or not mail_password:
        current_app.logger.error("MAIL_USERNAME and MAIL_PASSWORD are required")
        return False
    try:
        mail_port = int(os.environ.get("MAIL_PORT", "587"))
    except ValueError:
        current_app.logger.error("MAIL_PORT must be an integer")
        return False
    if not 1 <= mail_port <= 65535:
        current_app.logger.error("MAIL_PORT must be between 1 and 65535")
        return False

    message = EmailMessage()
    message["Subject"] = (
        "Your email verification code"
        if purpose == EMAIL_VERIFICATION
        else "Your password reset code"
    )
    message["From"] = mail_username
    message["To"] = to
    message.set_content(f"Your code is {code}. It expires in 10 minutes.")

    with smtplib.SMTP(mail_server, mail_port, timeout=10) as smtp:
        smtp.starttls()
        smtp.login(mail_username, mail_password)
        smtp.send_message(message)
    return True


def start_verification(email):
    user = repo.find_code_for_email(email, EMAIL_VERIFICATION)
    if not user:
        return "We couldn't find an account with that email address."
    if user["is_verified"]:
        return "This email address has already been verified."
    return _send_code(user, EMAIL_VERIFICATION)


def resend_verification(email):
    user = repo.find_code_for_email(email, EMAIL_VERIFICATION)
    if not user or user["is_verified"]:
        return "Start email verification again."
    return _send_code(user, EMAIL_VERIFICATION)


def start_password_reset(email):
    user = repo.find_code_for_email(email, PASSWORD_RESET)
    if not user or not user["is_verified"]:
        return None
    return _send_code(user, PASSWORD_RESET)


def _send_code(user, purpose):
    sent_at = user["sent_at"]
    now = int(time.time())
    if sent_at is not None and now - int(sent_at) < RESEND_WAIT:
        return "Please wait 30 seconds before requesting another code."

    code = f"{secrets.randbelow(1_000_000):06d}"
    try:
        if not send_email(user["email"], code, purpose):
            return "We couldn't send a code. Check the mail settings and try again."
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Could not send %s email", purpose)
        return "We couldn't send a code. Check the mail settings and try again."

    repo.save_code(
        user["user_id"],
        purpose,
        generate_password_hash(code),
        now,
        now + CODE_LIFETIME,
    )
    return None


def _consume_code(email, code, purpose, require_verified):
    user = repo.find_code_for_email(email, purpose)
    if (
        not user
        or not user["code_hash"]
        or bool(user["is_verified"]) != require_verified
    ):
        return None, "Invalid code. Request a new one."
    if user["expires_at"] is None or int(time.time()) > int(user["expires_at"]):
        return None, "This code has expired. Request a new one."
    if user["attempts"] >= MAX_ATTEMPTS:
        return None, "Too many attempts. Request a new code."

    repo.add_attempt(user["user_id"], purpose)
    if len(code) != 6 or not code.isdigit() or not check_password_hash(user["code_hash"], code):
        return None, "Invalid verification code. Please try again."
    if not repo.consume_code(user["user_id"], purpose, user["code_hash"]):
        return None, "This code has already been used. Request a new one."
    return user, None


def verify_code(email, code):
    user, error = _consume_code(email, code, EMAIL_VERIFICATION, False)
    if error:
        return error
    repo.mark_email_verified(user["user_id"])
    return None


def consume_password_reset(email, code):
    return _consume_code(email, code, PASSWORD_RESET, True)
