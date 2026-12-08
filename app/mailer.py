"""
Sends the verification and password-reset emails.

No SMTP settings in config.py? Then nothing is emailed: the message is
printed in the terminal so you can copy the link while developing.
"""
import smtplib
from email.message import EmailMessage

import config


class Mailer:
    @staticmethod
    def send(to_address, subject, body):
        print(f"\n--- EMAIL to {to_address} ---\n{subject}\n{body}\n---------------------------\n")
        if not config.SMTP_HOST:
            return
        message = EmailMessage()
        message["From"] = config.MAIL_FROM
        message["To"] = to_address
        message["Subject"] = subject
        message.set_content(body)
        try:
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as server:
                server.starttls()
                if config.SMTP_USER:
                    server.login(config.SMTP_USER, config.SMTP_PASSWORD)
                server.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            print(f"Could not send email: {error}")
