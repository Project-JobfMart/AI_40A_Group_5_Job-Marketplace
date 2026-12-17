"""Behave BDD environment setup using Flask test client and FakeDatabase."""

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from werkzeug.security import generate_password_hash
from app import create_app
from tests.conftest import FakeDatabase


def before_scenario(context, _scenario):
    context.tmp_dir = tempfile.TemporaryDirectory()
    context.db = FakeDatabase()
    context.app = create_app(
        test_config={
            "TESTING": True,
            "WTF_CSRF_ENABLED": True,
            "SECRET_KEY": "behave-test-secret",
            "UPLOAD_FOLDER": str(Path(context.tmp_dir.name) / "uploads"),
            "DEBUG": True,
        },
        db_override=context.db,
    )
    # Seed default administrator account
    context.db.execute(
        "INSERT INTO users (name, email, password_hash, role, verified, active) VALUES (%s, %s, %s, %s, %s, 1)",
        ("Admin", "admin@jobmart.np", generate_password_hash("AdminPass123!"), "admin", 1),
    )
    context.client = context.app.test_client()
    context.tokens = {}
    context.last_response = None


def after_scenario(context, _scenario):
    if hasattr(context, "tmp_dir"):
        context.tmp_dir.cleanup()
