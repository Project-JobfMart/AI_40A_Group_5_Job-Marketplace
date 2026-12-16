"""Email delivery service with SMTP support and safe dev console fallback."""

import logging
import smtplib
from email.message import EmailMessage
from typing import Mapping

logger = logging.getLogger(__name__)


class Mailer:
    """Dispatches verification and password reset links via SMTP or dev log."""

    @staticmethod
    def send_or_log(config: Mapping[str, object], to_email: str, subject: str, body: str) -> str:
        """Send email via SMTP when configured, otherwise log cleanly in development.

        Returns 'smtp' when dispatched over SMTP or 'console' in dev fallback mode.
        """
        mail_server = str(config.get("MAIL_SERVER") or "").strip()
        if mail_server:
            try:
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = str(config.get("MAIL_SENDER") or "noreply@jobmartnepal.org")
                msg["To"] = to_email
                msg.set_content(body)
                port = int(config.get("MAIL_PORT") or 587)
                with smtplib.SMTP(mail_server, port, timeout=10) as smtp:
                    if bool(config.get("MAIL_USE_TLS", True)):
                        smtp.starttls()
                    username = str(config.get("MAIL_USERNAME") or "")
                    password = str(config.get("MAIL_PASSWORD") or "")
                    if username and password:
                        smtp.login(username, password)
                    smtp.send_message(msg)
                return "smtp"
            except Exception as exc:
                logger.warning("SMTP dispatch failed (%s); logging link instead.", exc)
        logger.info("[DEV EMAIL] To: %s | %s\n%s", to_email, subject, body)
        return "console"
