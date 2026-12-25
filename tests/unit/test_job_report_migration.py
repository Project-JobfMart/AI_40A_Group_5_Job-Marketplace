import unittest

from app import _upgrade_legacy_job_report_user_id


class _Cursor:
    def __init__(self, user_id_nullable=False):
        self.user_id_nullable = user_id_nullable
        self.statements = []

    def execute(self, statement):
        self.statements.append(statement)

    def fetchall(self):
        return [
            {"Field": "user_id", "Null": "YES" if self.user_id_nullable else "NO"},
            {"Field": "reporter_id", "Null": "YES"},
        ]


class TestLegacyJobReportMigration(unittest.TestCase):
    def test_backfills_reporter_and_makes_legacy_user_id_nullable(self):
        cursor = _Cursor()

        _upgrade_legacy_job_report_user_id(cursor)

        self.assertIn(
            "UPDATE job_reports SET reporter_id = user_id "
            "WHERE reporter_id IS NULL AND user_id IS NOT NULL",
            cursor.statements,
        )
        self.assertIn(
            "ALTER TABLE job_reports MODIFY COLUMN user_id INT NULL",
            cursor.statements,
        )

    def test_does_not_alter_user_id_when_already_nullable(self):
        cursor = _Cursor(user_id_nullable=True)

        _upgrade_legacy_job_report_user_id(cursor)

        self.assertFalse(
            any(statement.startswith("ALTER TABLE") for statement in cursor.statements)
        )
