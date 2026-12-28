"""Unit tests verifying canonical schema.sql integrity and migrate_db.py behavior."""

import re
from pathlib import Path
from typing import Dict, List, Set

import pytest

from scripts import migrate_db

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schema.sql"
SCHEMA_SQL = SCHEMA_PATH.read_text(encoding="utf-8")

EXPECTED_TABLES = {
    "users",
    "tokens",
    "candidate_profiles",
    "companies",
    "skills",
    "candidate_skills",
    "jobs",
    "job_skills",
    "applications",
    "application_status_history",
    "notifications",
    "saved_jobs",
    "skill_taxonomy",
    "audit_logs",
    "evaluation_pairs",
    "admin_alerts",
    "job_reports",
}


class _FakeMigrationCursor:
    """In-memory fake cursor mimicking information_schema queries for migrate_db."""

    def __init__(
        self,
        tables: Set[str],
        columns: Dict[str, Dict[str, str]],
        indexes: Dict[str, Set[str]],
    ) -> None:
        self.tables = set(tables)
        self.columns = {k: dict(v) for k, v in columns.items()}
        self.indexes = {k: set(v) for k, v in indexes.items()}
        self.column_types = {
            "job_reports": {"status": "enum('pending','investigating','resolved','dismissed')"}
        }
        self.executed: List[str] = []
        self._results: List[dict] = []

    def execute(self, sql: str, params=()) -> None:
        self.executed.append(sql)
        upper = sql.upper()
        if "INFORMATION_SCHEMA.TABLES" in upper:
            self._results = [{"TABLE_NAME": t} for t in self.tables]
        elif "INFORMATION_SCHEMA.COLUMNS" in upper:
            table = params[1]
            if "COLUMN_TYPE" in upper:
                types = self.column_types.get(table, {})
                self._results = [
                    {"COLUMN_NAME": name, "COLUMN_TYPE": column_type}
                    for name, column_type in types.items()
                ]
            else:
                cols = self.columns.get(table, {})
                self._results = [
                    {"COLUMN_NAME": name, "IS_NULLABLE": nullable}
                    for name, nullable in cols.items()
                ]
        elif "INFORMATION_SCHEMA.STATISTICS" in upper:
            table = params[1]
            idxs = self.indexes.get(table, set())
            self._results = [{"INDEX_NAME": idx} for idx in idxs]
        else:
            self._results = []

    def fetchall(self) -> List[dict]:
        return list(self._results)


def _full_schema_state():
    columns = {t: {"id": "NO"} for t in EXPECTED_TABLES}
    for table, col, _def in migrate_db.ADD_COLUMNS:
        columns.setdefault(table, {})[col] = "YES"
    indexes = {t: set() for t in EXPECTED_TABLES}
    for table, idx, _cols in migrate_db.ADD_INDEXES:
        indexes.setdefault(table, set()).add(idx)
    return set(EXPECTED_TABLES), columns, indexes


class TestCanonicalSchema:
    def test_no_git_conflict_markers(self):
        for marker in ("<<<<<<<", "=======", ">>>>>>>"):
            assert marker not in SCHEMA_SQL

    def test_no_duplicate_create_table_definitions(self):
        names = re.findall(
            r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+`?([a-zA-Z0-9_]+)`?",
            SCHEMA_SQL,
            flags=re.IGNORECASE,
        )
        assert len(names) == len(set(names)), f"Duplicate tables found: {names}"
        assert set(names) == EXPECTED_TABLES

    def test_no_destructive_sql_statements(self):
        for forbidden in ("DROP DATABASE", "DROP TABLE", "TRUNCATE TABLE"):
            assert forbidden not in SCHEMA_SQL.upper()

    def test_no_mysql8_incompatible_add_column_if_not_exists(self):
        assert "ADD COLUMN IF NOT EXISTS" not in SCHEMA_SQL.upper()

    def test_skill_taxonomy_uses_composite_standard_primary_key(self):
        match = re.search(
            r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+skill_taxonomy\s*\((.*?)\)\s*ENGINE",
            SCHEMA_SQL,
            flags=re.IGNORECASE | re.DOTALL,
        )
        assert match is not None
        body = match.group(1)
        assert "PRIMARY KEY (source_skill, target_skill, source_standard)" in body
        assert "idx_skill_taxonomy_target" in body

    @pytest.mark.parametrize(
        "table_name,column_name",
        [
            ("companies", "verified"),
            ("companies", "logo_path"),
            ("companies", "industry"),
            ("companies", "company_size"),
            ("jobs", "deadline"),
            ("candidate_profiles", "photo_path"),
            ("applications", "interview_date"),
            ("job_reports", "reporter_id"),
            ("job_reports", "employer_id"),
            ("admin_alerts", "dedupe_key"),
        ],
    )
    def test_required_columns_exist_in_schema(self, table_name, column_name):
        match = re.search(
            rf"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+{table_name}\s*\((.*?)\)\s*ENGINE",
            SCHEMA_SQL,
            flags=re.IGNORECASE | re.DOTALL,
        )
        assert match is not None
        assert re.search(rf"\b{column_name}\b", match.group(1))

    def test_foreign_key_checks_reenabled_at_end(self):
        last_create = SCHEMA_SQL.upper().rfind("CREATE TABLE")
        last_fk_on = SCHEMA_SQL.upper().rfind("SET FOREIGN_KEY_CHECKS = 1")
        assert last_fk_on > last_create

    def test_duplicate_app_database_schema_removed(self):
        assert not (REPO_ROOT / "app" / "database" / "schema.sql").exists()


class TestMigrateDb:
    def test_create_table_statements_cover_expected_tables(self):
        names = [name for name, _ in migrate_db.CREATE_TABLE_STATEMENTS]
        assert len(names) == len(set(names))
        assert set(names) == EXPECTED_TABLES

    def test_create_table_statements_are_non_destructive(self):
        for name, sql in migrate_db.CREATE_TABLE_STATEMENTS:
            upper = sql.upper()
            assert "DROP TABLE" not in upper, name
            assert "DROP DATABASE" not in upper, name
            assert "TRUNCATE " not in upper, name
            assert "DELETE FROM " not in upper, name

    def test_migration_adds_missing_verified_deadline_and_index(self):
        tables, columns, indexes = _full_schema_state()
        columns["companies"].pop("verified")
        columns["companies"].pop("industry")
        columns["companies"].pop("company_size")
        columns["jobs"].pop("deadline")
        indexes["jobs"].discard("idx_jobs_deadline")
        tables.discard("application_status_history")

        cursor = _FakeMigrationCursor(tables, columns, indexes)
        actions = migrate_db.run_migration(cursor, "flask_crud", dry_run=False)

        assert any("companies" in a and "verified" in a for a in actions)
        assert any("companies" in a and "industry" in a for a in actions)
        assert any("companies" in a and "company_size" in a for a in actions)
        assert any("jobs" in a and "deadline" in a and "ADD COLUMN" in a for a in actions)
        assert any("idx_jobs_deadline" in a for a in actions)
        assert any("application_status_history" in a and "INSERT INTO" in a for a in actions)

    def test_migration_is_idempotent_when_schema_current(self):
        cursor = _FakeMigrationCursor(*_full_schema_state())
        actions = migrate_db.run_migration(cursor, "flask_crud", dry_run=False)
        assert actions == []

    def test_dry_run_does_not_execute_ddl(self):
        tables, columns, indexes = _full_schema_state()
        tables.discard("job_reports")
        columns["companies"].pop("verified")

        cursor = _FakeMigrationCursor(tables, columns, indexes)
        actions = migrate_db.run_migration(cursor, "flask_crud", dry_run=True)

        assert any("CREATE TABLE IF NOT EXISTS `job_reports`" in a for a in actions)
        assert not any("ALTER TABLE `job_reports`" in a for a in actions)
        assert any("companies" in a and "verified" in a for a in actions)
        assert not any(
            stmt.lstrip().upper().startswith(("CREATE ", "ALTER ", "UPDATE "))
            for stmt in cursor.executed
        )

    def test_case_insensitive_table_and_column_matching(self):
        tables, columns, indexes = _full_schema_state()
        tables = {t.upper() for t in tables}
        columns = {t: {c.upper(): v for c, v in cols.items()} for t, cols in columns.items()}
        indexes = {t: {i.upper() for i in idxs} for t, idxs in indexes.items()}

        cursor = _FakeMigrationCursor(tables, columns, indexes)
        actions = migrate_db.run_migration(cursor, "flask_crud", dry_run=False)
        assert actions == []

    def test_legacy_job_reports_user_id_backfilled_and_made_nullable(self):
        tables, columns, indexes = _full_schema_state()
        columns["job_reports"]["user_id"] = "NO"

        cursor = _FakeMigrationCursor(tables, columns, indexes)
        actions = migrate_db.run_migration(cursor, "flask_crud", dry_run=False)

        assert any("SET `reporter_id` = `user_id`" in a for a in actions)
        assert any("MODIFY COLUMN `user_id` INT NULL" in a for a in actions)

    def test_legacy_job_report_status_enum_is_migrated(self):
        cursor = _FakeMigrationCursor(*_full_schema_state())
        cursor.column_types["job_reports"]["status"] = "enum('open','dismissed','resolved')"

        actions = migrate_db.run_migration(cursor, "flask_crud", dry_run=False)

        assert any("ENUM('open','pending','investigating','resolved','dismissed')" in a for a in actions)
        assert any("SET `status` = 'pending' WHERE `status` = 'open'" in a for a in actions)
        assert any(
            "ENUM('pending','investigating','resolved','dismissed')" in a
            for a in actions
        )
        status_statements = [
            statement
            for statement in cursor.executed
            if statement.startswith(
                ("ALTER TABLE `job_reports` MODIFY COLUMN `status`", "UPDATE `job_reports` SET `status`")
            )
        ]
        assert status_statements == actions
