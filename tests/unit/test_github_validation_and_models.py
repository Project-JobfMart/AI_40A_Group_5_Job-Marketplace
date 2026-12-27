"""Unit tests for preserved GitHub repository validation, role aliases, BaseModel, and Mailer."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.models.base_model import BaseModel
from app.services.mailer import Mailer
from app.validation import (
    clean_form,
    normalize_role,
    password_error_message,
    password_failures,
    valid_email_address,
    validate_cover_note,
    validate_cv_extension,
    validate_registration,
)


class _StubDB:
    def __init__(self):
        self.calls = []

    def fetch_all(self, query, params=()):
        self.calls.append(("fetch_all", query, params))
        return [{"id": 1}]

    def fetch_one(self, query, params=()):
        self.calls.append(("fetch_one", query, params))
        if "COUNT(*)" in query:
            return {"total": 3}
        return {"id": 1}

    def execute(self, query, params=()):
        self.calls.append(("execute", query, params))
        return 1


class TestGithubValidationAndOOPCore(unittest.TestCase):
    def test_role_normalization_supports_github_and_new_aliases(self):
        self.assertEqual(normalize_role("candidate"), "seeker")
        self.assertEqual(normalize_role("job_seeker"), "seeker")
        self.assertEqual(normalize_role("Job Seeker"), "seeker")
        self.assertEqual(normalize_role("seeker"), "seeker")
        self.assertEqual(normalize_role("employer"), "employer")
        self.assertEqual(normalize_role("administrator"), "admin")
        self.assertEqual(normalize_role("admin"), "admin")
        self.assertIsNone(normalize_role("superuser"))

    def test_password_rules_and_registration_validation(self):
        self.assertIn("uppercase", password_failures("weakpass1", "a@b.com"))
        self.assertIn("not_email", password_failures("Aakash123", "aakash@np.org"))
        msg = password_error_message(["length", "digit"])
        self.assertIn("at least 8 characters", msg)

        cleaned = clean_form({
            "role": "candidate",
            "name": "  Sita   Rai ",
            "email": " SITA@Example.NP ",
            "password": "Password123",
            "confirm_password": "Password123",
        })
        self.assertEqual(cleaned["role"], "seeker")
        self.assertEqual(cleaned["name"], "Sita Rai")
        self.assertEqual(cleaned["email"], "sita@example.np")
        self.assertEqual(validate_registration(cleaned), {})
        self.assertTrue(valid_email_address("sita@example.np"))
        self.assertFalse(valid_email_address("bad-email"))

    def test_cover_note_and_cv_extension_rules(self):
        self.assertEqual(validate_cover_note("  Excited to join!  "), ("Excited to join!", None))
        _, err = validate_cover_note("x" * 1001)
        self.assertIsNotNone(err)
        ok, ext = validate_cv_extension("resume.PDF")
        self.assertTrue(ok)
        self.assertEqual(ext, "pdf")
        ok_docx, ext_docx = validate_cv_extension("resume.docx")
        self.assertTrue(ok_docx)
        self.assertEqual(ext_docx, "docx")
        ok_txt, _ = validate_cv_extension("resume.txt")
        self.assertFalse(ok_txt)
        ok_bad, _ = validate_cv_extension("malware.exe")
        self.assertFalse(ok_bad)

    def test_base_model_rejects_unsafe_sql_identifiers(self):
        class DemoModel(BaseModel):
            table_name = "users"

        db = _StubDB()
        model = DemoModel(db)
        self.assertEqual(model.count_all(), 3)
        self.assertEqual(model.find_by("email", "a@b.np"), {"id": 1})
        with self.assertRaises(ValueError):
            model.find_all("id; DROP TABLE users")
        with self.assertRaises(ValueError):
            model.find_by("email = 1 OR 1=1 --", "x")

    def test_mailer_console_fallback_without_smtp(self):
        mode = Mailer.send_or_log({"MAIL_SERVER": ""}, "user@nepal.org", "Verify", "Link here")
        self.assertEqual(mode, "console")


if __name__ == "__main__":
    unittest.main()
