import os

# Flask settings
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-key")

# MySQL settings (database flask_crud must already exist - see README)
MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "YourNewPassword123!")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "flask_crud")

# Email (User Stories #2 and #4).
# If SMTP_HOST is empty, emails are NOT sent: the verification / reset link
# is printed in the terminal where you run `python run.py`.
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
MAIL_FROM = os.environ.get("MAIL_FROM", "noreply@jobmart.local")

# Public address used inside emailed links, e.g. https://jobmart.example.com
# Leave empty while developing (the link then uses the browser address).
BASE_URL = os.environ.get("BASE_URL", "")

# Password reset links stop working after this many hours
RESET_TOKEN_HOURS = 1
