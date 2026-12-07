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


def send_email(to, code):
    mail_server = os.environ.get("MAIL_SERVER")
    mail_username = os.environ.get("MAIL_USERNAME")
    mail_password = os.environ.get("MAIL_PASSWORD")
    mail_port = int(os.environ.get("MAIL_PORT", "587"))

    if not mail_server:
        if current_app.debug:
            current_app.logger.warning("Development verification code for %s: %s", to, code)
            return True
        current_app.logger.error("MAIL_SERVER is not configured")
        return False
    if not mail_username or not mail_password:
        current_app.logger.error("MAIL_USERNAME and MAIL_PASSWORD are required")
        return False

    message = EmailMessage()
    message["Subject"] = "Your email verification code"
    message["From"] = mail_username
    message["To"] = to
    message.set_content(f"Your verification code is {code}. It expires in 10 minutes.")

    with smtplib.SMTP(mail_server, mail_port, timeout=10) as smtp:
        smtp.starttls()
        smtp.login(mail_username, mail_password)
        smtp.send_message(message)
    return True


def start_verification(email):
    email = email.strip().lower()
    if not email:
        return "Enter a valid email address."

    user = repo.create_pending_email(email)
    if user["is_verified"]:
        return "This email address has already been verified."
    return _send_code(user)


def resend_verification(email):
    user = repo.find_by_email(email)
    if not user or user["is_verified"]:
        return "Start email verification again."
    return _send_code(user)


def _send_code(user):
    sent_at = user["code_sent_at"]
    if sent_at is not None and time.time() - float(sent_at) < RESEND_WAIT:
        return "Please wait 30 seconds before requesting another code."

    code = f"{secrets.randbelow(1_000_000):06d}"
    try:
        if not send_email(user["email"], code):
            return "We couldn't send a code. Check the mail settings and try again."
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Could not send verification email")
        return "We couldn't send a code. Check the mail settings and try again."

    repo.save_code(user["email"], generate_password_hash(code), time.time())
    return None


def verify_code(email, code):
    user = repo.find_by_email(email)
    if not user or not user["code_hash"]:
        return "Invalid code. Request a new one."
    if user["code_sent_at"] is None or time.time() - float(user["code_sent_at"]) > CODE_LIFETIME:
        return "This code has expired. Request a new one."
    if user["code_attempts"] >= MAX_ATTEMPTS:
        return "Too many attempts. Request a new code."

    repo.add_attempt(email)
    if len(code) != 6 or not code.isdigit() or not check_password_hash(user["code_hash"], code):
        return "Invalid verification code. Please try again."

    repo.mark_verified(email)
    return None
