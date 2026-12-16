"""Application configuration for Jobmart Nepal (FlaskApp-OOP)."""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration shared across environments."""

    APP_NAME = "Jobmart Nepal"
    APP_TAGLINE = "Your Career. Our Priority."

    SECRET_KEY = os.environ.get("SECRET_KEY") or os.urandom(32).hex()

    # MySQL / PyMySQL settings
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "Softwarica2064")
    DB_NAME = os.environ.get("DB_NAME", "flask_crud")

    # Session & security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(
        hours=int(os.environ.get("SESSION_LIFETIME_HOURS", "12"))
    )

    # Private CV upload settings (outside app/static/)
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    UPLOAD_MAX_MB = int(os.environ.get("UPLOAD_MAX_MB", "5"))
    MAX_CONTENT_LENGTH = UPLOAD_MAX_MB * 1024 * 1024
    ALLOWED_CV_EXTENSIONS = {"pdf", "docx", "txt"}

    # Pagination & Tokens
    JOBS_PER_PAGE = int(os.environ.get("JOBS_PER_PAGE", "6"))
    VERIFY_TOKEN_EXPIRY_HOURS = 24
    RESET_TOKEN_EXPIRY_MINUTES = 30

    # SMTP settings (optional; console log fallback in dev)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_SENDER = os.environ.get("MAIL_SENDER", "noreply@jobmartnepal.org")

    # Explainable matching weights (sum = 100)
    MATCH_WEIGHTS = {
        "skills": 40,
        "experience": 20,
        "education": 15,
        "location": 15,
        "preferences": 10,
    }
    SEMANTIC_MODEL_NAME = os.environ.get("SEMANTIC_MODEL_NAME", "all-MiniLM-L6-v2")
    SEMANTIC_SIMILARITY_THRESHOLD = float(
        os.environ.get("SEMANTIC_SIMILARITY_THRESHOLD", "0.55")
    )
    ALLOWED_LOCATIONS = [
        "Kathmandu",
        "Lalitpur",
        "Bhaktapur",
        "Pokhara",
        "Biratnagar",
        "Chitwan",
        "Butwal",
        "Remote",
    ]


class TestingConfig(Config):
    """Testing configuration used by pytest and behave."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret-key-not-for-production"
