"""Safe, idempotent, non-destructive database migration script for JobMart Nepal.

Compatible with MySQL 8, MariaDB, and TiDB Cloud.

What this script does:
- Ensures all required tables exist using CREATE TABLE IF NOT EXISTS.
- Checks information_schema.COLUMNS before adding any missing column
  (never uses MySQL 8-incompatible `ADD COLUMN IF NOT EXISTS`).
- Checks information_schema.STATISTICS before creating any missing index.
- Backfills legacy job_reports.reporter_id from job_reports.user_id when present
  and makes legacy user_id nullable.
- Converts legacy job_reports.status values from `open` to `pending`.
- Never runs DROP DATABASE, DROP TABLE, TRUNCATE, or DELETE.
- Never overwrites existing column values.
- Safe to execute repeatedly.

Usage:
    python migrate_db.py            # Apply pending migrations
    python migrate_db.py --dry-run  # Preview SQL statements without modifying the DB
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


# Order matters for foreign keys when creating fresh tables.
CREATE_TABLE_STATEMENTS: List[Tuple[str, str]] = [
    (
        "users",
        """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            email VARCHAR(190) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role ENUM('seeker', 'employer', 'admin') NOT NULL DEFAULT 'seeker',
            verified TINYINT(1) NOT NULL DEFAULT 0,
            active TINYINT(1) NOT NULL DEFAULT 1,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_users_role_active (role, active)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "tokens",
        """
        CREATE TABLE IF NOT EXISTS tokens (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            purpose ENUM('verify', 'reset') NOT NULL,
            token_hash CHAR(64) NOT NULL,
            expires_at DATETIME NOT NULL,
            used_at DATETIME NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_tokens_hash (token_hash),
            CONSTRAINT fk_tokens_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "candidate_profiles",
        """
        CREATE TABLE IF NOT EXISTS candidate_profiles (
            user_id INT PRIMARY KEY,
            headline VARCHAR(200) NOT NULL DEFAULT '',
            education VARCHAR(60) NOT NULL DEFAULT 'Bachelors',
            experience_years INT NOT NULL DEFAULT 0,
            location VARCHAR(100) NOT NULL DEFAULT 'Kathmandu',
            preferences_json JSON NOT NULL,
            cv_filename VARCHAR(255) NULL,
            cv_path VARCHAR(255) NULL,
            photo_path VARCHAR(255) NULL,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            CONSTRAINT fk_cand_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "companies",
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INT AUTO_INCREMENT PRIMARY KEY,
            owner_id INT NOT NULL,
            name VARCHAR(160) NOT NULL,
            description TEXT NOT NULL,
            location VARCHAR(100) NOT NULL DEFAULT 'Kathmandu',
            website VARCHAR(255) NOT NULL DEFAULT '',
            industry VARCHAR(100) NOT NULL DEFAULT '',
            company_size VARCHAR(40) NOT NULL DEFAULT '',
            logo_path VARCHAR(255) NULL,
            verified TINYINT(1) NOT NULL DEFAULT 0,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_company_owner (owner_id),
            CONSTRAINT fk_company_owner FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "skills",
        """
        CREATE TABLE IF NOT EXISTS skills (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE,
            category VARCHAR(80) NOT NULL DEFAULT 'Technical',
            taxonomy_code VARCHAR(64) NOT NULL DEFAULT ''
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "candidate_skills",
        """
        CREATE TABLE IF NOT EXISTS candidate_skills (
            user_id INT NOT NULL,
            skill_id INT NOT NULL,
            level ENUM('Beginner', 'Intermediate', 'Advanced') NOT NULL DEFAULT 'Intermediate',
            PRIMARY KEY (user_id, skill_id),
            CONSTRAINT fk_cs_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            CONSTRAINT fk_cs_skill FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "jobs",
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            company_id INT NOT NULL,
            title VARCHAR(180) NOT NULL,
            description TEXT NOT NULL,
            location VARCHAR(100) NOT NULL,
            type ENUM('Full-time', 'Part-time', 'Internship', 'Contract', 'Remote') NOT NULL DEFAULT 'Full-time',
            salary VARCHAR(100) NOT NULL DEFAULT 'Negotiable',
            salary_min_npr INT NOT NULL DEFAULT 0,
            min_experience INT NOT NULL DEFAULT 0,
            education VARCHAR(60) NOT NULL DEFAULT 'Bachelors',
            remote_ok TINYINT(1) NOT NULL DEFAULT 0,
            status ENUM('open', 'closed', 'removed') NOT NULL DEFAULT 'open',
            deadline DATE NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_jobs_status_created (status, created_at),
            INDEX idx_jobs_location_type (location, type),
            INDEX idx_jobs_deadline (deadline),
            CONSTRAINT fk_jobs_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "job_skills",
        """
        CREATE TABLE IF NOT EXISTS job_skills (
            job_id INT NOT NULL,
            skill_id INT NOT NULL,
            required TINYINT(1) NOT NULL DEFAULT 1,
            PRIMARY KEY (job_id, skill_id),
            CONSTRAINT fk_js_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            CONSTRAINT fk_js_skill FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "applications",
        """
        CREATE TABLE IF NOT EXISTS applications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            job_id INT NOT NULL,
            user_id INT NOT NULL,
            status ENUM('Applied', 'Under Review', 'Shortlisted', 'Interview', 'Offered', 'Rejected') NOT NULL DEFAULT 'Applied',
            cover_note TEXT NOT NULL,
            interview_date VARCHAR(10) NULL,
            interview_time VARCHAR(8) NULL,
            interview_type VARCHAR(30) NULL,
            interview_location VARCHAR(255) NULL,
            meeting_link VARCHAR(255) NULL,
            interview_instructions TEXT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE KEY uq_application_job_user (job_id, user_id),
            INDEX idx_apps_user (user_id),
            CONSTRAINT fk_apps_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            CONSTRAINT fk_apps_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "application_status_history",
        """
        CREATE TABLE IF NOT EXISTS application_status_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            application_id INT NOT NULL,
            status ENUM('Applied', 'Under Review', 'Shortlisted', 'Interview', 'Offered', 'Rejected') NOT NULL,
            changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_application_status_history_app_date (application_id, changed_at, id),
            CONSTRAINT fk_application_status_history_application
                FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "notifications",
        """
        CREATE TABLE IF NOT EXISTS notifications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            message VARCHAR(255) NOT NULL,
            link VARCHAR(255) NOT NULL DEFAULT '',
            is_read TINYINT(1) NOT NULL DEFAULT 0,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_notif_user_read (user_id, is_read),
            CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "saved_jobs",
        """
        CREATE TABLE IF NOT EXISTS saved_jobs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            job_id INT NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_saved_job_user_job (user_id, job_id),
            INDEX idx_saved_jobs_user_created (user_id, created_at),
            CONSTRAINT fk_saved_jobs_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            CONSTRAINT fk_saved_jobs_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "skill_taxonomy",
        """
        CREATE TABLE IF NOT EXISTS skill_taxonomy (
            source_skill VARCHAR(100) NOT NULL,
            target_skill VARCHAR(100) NOT NULL,
            relation_type VARCHAR(80) NOT NULL,
            similarity_weight DECIMAL(4,3) NOT NULL,
            source_standard VARCHAR(40) NOT NULL,
            PRIMARY KEY (source_skill, target_skill, source_standard),
            INDEX idx_skill_taxonomy_target (target_skill)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "audit_logs",
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            actor_id INT NULL,
            action VARCHAR(80) NOT NULL,
            target VARCHAR(160) NOT NULL,
            details VARCHAR(255) NOT NULL DEFAULT '',
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_audit_created (created_at),
            CONSTRAINT fk_audit_actor FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "evaluation_pairs",
        """
        CREATE TABLE IF NOT EXISTS evaluation_pairs (
            job_id INT NOT NULL,
            candidate_user_id INT NOT NULL,
            relevance_label INT NOT NULL,
            PRIMARY KEY (job_id, candidate_user_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "admin_alerts",
        """
        CREATE TABLE IF NOT EXISTS admin_alerts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(150) NOT NULL,
            message VARCHAR(500) NOT NULL,
            category VARCHAR(30) NOT NULL,
            priority ENUM('high', 'medium', 'low') NOT NULL DEFAULT 'low',
            link VARCHAR(255) NULL,
            dedupe_key VARCHAR(191) NULL,
            is_read TINYINT(1) NOT NULL DEFAULT 0,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_admin_alert_dedupe (dedupe_key),
            INDEX idx_admin_alert_read_created (is_read, created_at),
            INDEX idx_admin_alert_priority (priority),
            INDEX idx_admin_alert_category (category)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
    (
        "job_reports",
        """
        CREATE TABLE IF NOT EXISTS job_reports (
            id INT AUTO_INCREMENT PRIMARY KEY,
            job_id INT NOT NULL,
            employer_id INT NOT NULL,
            reporter_id INT NOT NULL,
            reason VARCHAR(100) NOT NULL,
            description TEXT NOT NULL,
            evidence_url VARCHAR(500) NOT NULL DEFAULT '',
            status ENUM('pending', 'investigating', 'resolved', 'dismissed') NOT NULL DEFAULT 'pending',
            admin_notes TEXT NULL,
            reviewed_by INT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_job_reports_job_reporter_status (job_id, reporter_id, status),
            INDEX idx_job_reports_status_created (status, created_at),
            INDEX idx_job_reports_reason_status (reason, status),
            INDEX idx_job_reports_employer (employer_id),
            CONSTRAINT fk_job_reports_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            CONSTRAINT fk_job_reports_employer FOREIGN KEY (employer_id) REFERENCES users(id) ON DELETE CASCADE,
            CONSTRAINT fk_job_reports_reporter FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
            CONSTRAINT fk_job_reports_reviewer FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
    ),
]

# Additive column migrations: (table, column, SQL column definition)
ADD_COLUMNS: List[Tuple[str, str, str]] = [
    ("candidate_profiles", "photo_path", "VARCHAR(255) NULL"),
    ("companies", "logo_path", "VARCHAR(255) NULL"),
    ("companies", "verified", "TINYINT(1) NOT NULL DEFAULT 0"),
    ("companies", "industry", "VARCHAR(100) NOT NULL DEFAULT ''"),
    ("companies", "company_size", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("jobs", "deadline", "DATE NULL"),
    ("applications", "interview_date", "VARCHAR(10) NULL"),
    ("applications", "interview_time", "VARCHAR(8) NULL"),
    ("applications", "interview_type", "VARCHAR(30) NULL"),
    ("applications", "interview_location", "VARCHAR(255) NULL"),
    ("applications", "meeting_link", "VARCHAR(255) NULL"),
    ("applications", "interview_instructions", "TEXT NULL"),
    ("job_reports", "employer_id", "INT NULL"),
    ("job_reports", "reporter_id", "INT NULL"),
    ("job_reports", "description", "TEXT NULL"),
    ("job_reports", "evidence_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
    ("job_reports", "admin_notes", "TEXT NULL"),
    ("job_reports", "reviewed_by", "INT NULL"),
    (
        "job_reports",
        "updated_at",
        "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
    ),
]

# Additive index migrations: (table, index_name, columns_sql)
ADD_INDEXES: List[Tuple[str, str, str]] = [
    ("jobs", "idx_jobs_deadline", "(deadline)"),
]


def _connect(use_tidb: bool = False):
    if use_tidb:
        host = os.environ.get("TIDB_HOST", "")
        port = int(os.environ.get("TIDB_PORT", "4000"))
        user = os.environ.get("TIDB_USER", "")
        password = os.environ.get("TIDB_PASSWORD", "")
        database = os.environ.get("TIDB_DB", "flask_crud")
        ca_path = os.environ.get("TIDB_CA_PATH", "")
    else:
        host = os.environ.get("DB_HOST") or os.environ.get("MYSQL_HOST", "localhost")
        port = int(os.environ.get("DB_PORT") or os.environ.get("MYSQL_PORT", "3306"))
        user = os.environ.get("DB_USER") or os.environ.get("MYSQL_USER", "root")
        password = os.environ.get("DB_PASSWORD") or os.environ.get("MYSQL_PASSWORD", "")
        database = os.environ.get("DB_NAME") or os.environ.get("MYSQL_DATABASE", "flask_crud")
        ca_path = os.environ.get("DB_SSL_CA", "")

    conn_args = dict(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )
    if ca_path and os.path.exists(ca_path):
        conn_args["ssl"] = {"ca": ca_path}
    elif use_tidb:
        try:
            import certifi

            conn_args["ssl"] = {"ca": certifi.where()}
        except ImportError:
            conn_args["ssl"] = {}

    try:
        return pymysql.connect(**conn_args), database
    except pymysql.MySQLError as exc:
        is_root_login_denied = (
            not use_tidb
            and exc.args
            and exc.args[0] == 1045
            and host in {"localhost", "127.0.0.1"}
            and user == "root"
            and password
        )
        if not is_root_login_denied:
            raise
        conn_args["password"] = ""
        return pymysql.connect(**conn_args), database


def _existing_tables(cursor, db_name: str) -> set:
    cursor.execute(
        """
        SELECT TABLE_NAME
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = %s
        """,
        (db_name,),
    )
    return {row["TABLE_NAME"].lower() for row in cursor.fetchall()}


def _existing_columns(cursor, db_name: str, table: str) -> Dict[str, str]:
    cursor.execute(
        """
        SELECT COLUMN_NAME, IS_NULLABLE
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """,
        (db_name, table),
    )
    return {row["COLUMN_NAME"].lower(): row["IS_NULLABLE"] for row in cursor.fetchall()}


def _existing_column_types(cursor, db_name: str, table: str) -> Dict[str, str]:
    cursor.execute(
        """
        SELECT COLUMN_NAME, COLUMN_TYPE
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """,
        (db_name, table),
    )
    return {row["COLUMN_NAME"].lower(): row["COLUMN_TYPE"].lower() for row in cursor.fetchall()}


def _existing_indexes(cursor, db_name: str, table: str) -> set:
    cursor.execute(
        """
        SELECT DISTINCT INDEX_NAME
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """,
        (db_name, table),
    )
    return {row["INDEX_NAME"].lower() for row in cursor.fetchall()}


def run_migration(cursor, db_name: str, dry_run: bool = False) -> List[str]:
    """Apply non-destructive schema migrations and return list of actions taken."""
    actions: List[str] = []
    tables = _existing_tables(cursor, db_name)

    # 1. Create missing tables safely
    planned_creates = set()
    for table_name, create_sql in CREATE_TABLE_STATEMENTS:
        if table_name.lower() not in tables:
            actions.append(f"CREATE TABLE IF NOT EXISTS `{table_name}`")
            planned_creates.add(table_name.lower())
            if not dry_run:
                cursor.execute(create_sql.strip())
                tables.add(table_name.lower())

    if "application_status_history" in planned_creates and "applications" in tables:
        backfill_sql = (
            "INSERT INTO application_status_history (application_id, status, changed_at) "
            "SELECT a.id, a.status, COALESCE(a.updated_at, a.created_at) "
            "FROM applications a LEFT JOIN application_status_history h "
            "ON h.application_id = a.id WHERE h.id IS NULL"
        )
        actions.append(backfill_sql)
        if not dry_run:
            cursor.execute(backfill_sql)

    # 2. Add missing columns safely (MySQL 8 / MariaDB / TiDB compatible)
    for table_name, col_name, col_def in ADD_COLUMNS:
        if table_name.lower() in planned_creates or table_name.lower() not in tables:
            continue
        columns = _existing_columns(cursor, db_name, table_name)
        if col_name.lower() not in columns:
            stmt = f"ALTER TABLE `{table_name}` ADD COLUMN `{col_name}` {col_def}"
            actions.append(stmt)
            if not dry_run:
                cursor.execute(stmt)

    # 3. Backfill legacy job_reports.user_id -> reporter_id if present
    if "job_reports" in tables:
        jr_cols = _existing_columns(cursor, db_name, "job_reports")
        if "user_id" in jr_cols and "reporter_id" in jr_cols:
            backfill_sql = (
                "UPDATE `job_reports` SET `reporter_id` = `user_id` "
                "WHERE `reporter_id` IS NULL AND `user_id` IS NOT NULL"
            )
            actions.append(backfill_sql)
            if not dry_run:
                cursor.execute(backfill_sql)
            if jr_cols["user_id"] == "NO":
                alter_sql = "ALTER TABLE `job_reports` MODIFY COLUMN `user_id` INT NULL"
                actions.append(alter_sql)
                if not dry_run:
                    cursor.execute(alter_sql)

        status_type = _existing_column_types(cursor, db_name, "job_reports").get("status", "")
        if status_type == "enum('open','dismissed','resolved')":
            expand_status_sql = (
                "ALTER TABLE `job_reports` MODIFY COLUMN `status` "
                "ENUM('open','pending','investigating','resolved','dismissed') "
                "NOT NULL DEFAULT 'pending'"
            )
            normalize_status_sql = (
                "UPDATE `job_reports` SET `status` = 'pending' WHERE `status` = 'open'"
            )
            contract_status_sql = (
                "ALTER TABLE `job_reports` MODIFY COLUMN `status` "
                "ENUM('pending','investigating','resolved','dismissed') "
                "NOT NULL DEFAULT 'pending'"
            )
            for statement in (
                expand_status_sql,
                normalize_status_sql,
                contract_status_sql,
            ):
                actions.append(statement)
                if not dry_run:
                    cursor.execute(statement)

    # 4. Add missing indexes safely
    for table_name, index_name, cols_sql in ADD_INDEXES:
        if table_name.lower() in planned_creates or table_name.lower() not in tables:
            continue
        indexes = _existing_indexes(cursor, db_name, table_name)
        if index_name.lower() not in indexes:
            stmt = f"ALTER TABLE `{table_name}` ADD INDEX `{index_name}` {cols_sql}"
            actions.append(stmt)
            if not dry_run:
                cursor.execute(stmt)

    return actions


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Safe idempotent DB migration for JobMart Nepal.")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without modifying DB.")
    parser.add_argument("--tidb", action="store_true", help="Use TIDB_* env vars instead of DB_*.")
    args = parser.parse_args(argv)

    conn, db_name = _connect(use_tidb=args.tidb)
    try:
        with conn.cursor() as cursor:
            actions = run_migration(cursor, db_name, dry_run=args.dry_run)
        if args.dry_run:
            conn.rollback()
            print(f"[DRY RUN] Database: {db_name}")
        else:
            conn.commit()
            print(f"[APPLIED] Database: {db_name}")

        if not actions:
            print("Schema is already up to date. No changes needed.")
        else:
            for action in actions:
                print(f"  - {action}")
            print(f"Total actions: {len(actions)}")
        return 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
