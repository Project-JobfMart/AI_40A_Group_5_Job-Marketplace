"""Flask application factory, CSRF middleware, session user loader, and CLI commands."""

import hmac
import os
import secrets
from pathlib import Path
from typing import Optional


def _upgrade_legacy_job_report_user_id(cursor) -> None:
    cursor.execute("SHOW COLUMNS FROM job_reports")
    columns = {row["Field"]: row for row in cursor.fetchall()}
    if "user_id" not in columns or "reporter_id" not in columns:
        return

    cursor.execute(
        "UPDATE job_reports SET reporter_id = user_id "
        "WHERE reporter_id IS NULL AND user_id IS NOT NULL"
    )
    if columns["user_id"]["Null"] == "NO":
        cursor.execute("ALTER TABLE job_reports MODIFY COLUMN user_id INT NULL")


def create_app(test_config: Optional[dict] = None, db_override: Optional[object] = None):
    """Create and configure the Jobmart Nepal Flask application."""
    import click
    from flask import Flask, g, jsonify, render_template, request, session
    from werkzeug.security import generate_password_hash

    from config import Config
    from app.database import Database

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Attach Database instance (allows test injection without global state mutation)
    if db_override is not None:
        app.extensions["db"] = db_override
        db = db_override
        existing_admin = db.fetch_one(
            "SELECT id FROM users WHERE email = %s",
            ("admin@jobmart.np",),
        )
        if existing_admin is None:
            db.execute(
                "INSERT INTO users (name, email, password_hash, role, verified, active) "
                "VALUES (%s, %s, %s, 'admin', 1, 1)",
                (
                    "JobMart Admin",
                    "admin@jobmart.np",
                    generate_password_hash("AdminPass123!"),
                ),
            )
            if hasattr(db, "users"):
                seeded_admin = next(
                    (user for user in db.users if user["email"] == "admin@jobmart.np"),
                    None,
                )
                if seeded_admin:
                    seeded_admin["role"] = "admin"
    else:
        app.extensions["db"] = Database(
            host=app.config["DB_HOST"],
            port=app.config["DB_PORT"],
            user=app.config["DB_USER"],
            password=app.config["DB_PASSWORD"],
            database=app.config["DB_NAME"],
        )

    current_db = app.extensions["db"]
    if hasattr(current_db, "close_connection"):
        app.teardown_appcontext(lambda exc: current_db.close_connection())

    def _get_or_create_csrf() -> str:
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return token

    @app.before_request
    def protect_and_load_context():
        """Validate CSRF on state-changing requests and load active session user."""
        _get_or_create_csrf()

        # CSRF check in before_request
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            csrf_enabled = app.config.get("WTF_CSRF_ENABLED", True)
            if csrf_enabled:
                expected = session.get("_csrf_token", "")
                provided = (
                    request.form.get("_csrf_token")
                    or request.headers.get("X-CSRF-Token")
                    or ""
                )
                if not expected or not provided or not hmac.compare_digest(expected, provided):
                    if request.path.startswith("/api/"):
                        return jsonify({"error": "Invalid or missing CSRF token."}), 403
                    return render_template("errors/403.html", message="Invalid or expired CSRF token."), 403

        # Load current authenticated user from database if logged in
        g.current_user = None
        user_id = session.get("user_id")
        if user_id:
            db: Database = app.extensions["db"]
            user = db.fetch_one(
                "SELECT id, name, email, role, verified, active FROM users WHERE id = %s",
                (user_id,),
            )
            if user and user.get("active"):
                g.current_user = user
            else:
                session.clear()

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": _get_or_create_csrf(),
            "current_user": getattr(g, "current_user", None),
            "app_name": app.config["APP_NAME"],
            "app_tagline": app.config["APP_TAGLINE"],
        }

    # Register OOP Blueprint route classes
    from app.routes import register_routes

    register_routes(app)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Access denied (403)."}), 403
        return render_template("errors/403.html", message="You do not have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found (404)."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error (500)."}), 500
        return render_template("errors/500.html"), 500

    # CLI commands for schema setup and initial administrator creation
    @app.cli.command("init-db")
    def init_db_cmd():
        """Execute schema.sql against configured MySQL database."""
        schema_path = Path(app.root_path).parent / "schema.sql"
        sql_text = schema_path.read_text(encoding="utf-8")
        db: Database = app.extensions["db"]
        with db.transaction() as cursor:
            for stmt in sql_text.split(";"):
                lines = [
                    line for line in stmt.splitlines()
                    if line.strip() and not line.strip().startswith("--")
                ]
                cleaned = "\n".join(lines).strip()
                if cleaned:
                    cursor.execute(cleaned)

            cursor.execute("SHOW COLUMNS FROM jobs")
            job_columns = {row["Field"] for row in cursor.fetchall()}

            if "company_id" not in job_columns and "employer_id" in job_columns:
                cursor.execute("ALTER TABLE jobs ADD COLUMN company_id INT NULL AFTER id")
                cursor.execute(
                    """
                    UPDATE jobs j
                    JOIN companies c ON c.owner_id = j.employer_id
                    SET j.company_id = c.id
                    """
                )
                cursor.execute(
                    "DELETE FROM jobs WHERE company_id IS NULL"
                )
                cursor.execute("ALTER TABLE jobs MODIFY company_id INT NOT NULL")
                cursor.execute(
                    """
                    ALTER TABLE jobs
                    ADD CONSTRAINT fk_jobs_company
                    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
                    """
                )
                job_columns.add("company_id")

            if "type" not in job_columns and "job_type" in job_columns:
                cursor.execute(
                    "ALTER TABLE jobs ADD COLUMN type ENUM('Full-time','Part-time','Internship','Contract','Remote') NOT NULL DEFAULT 'Full-time'"
                )
                cursor.execute("UPDATE jobs SET type = job_type")

            if "salary" not in job_columns:
                cursor.execute(
                    "ALTER TABLE jobs ADD COLUMN salary VARCHAR(100) NOT NULL DEFAULT 'Negotiable'"
                )
                if "salary_range" in job_columns:
                    cursor.execute("UPDATE jobs SET salary = COALESCE(NULLIF(salary_range, ''), 'Negotiable')")

            if "salary_min_npr" not in job_columns:
                cursor.execute("ALTER TABLE jobs ADD COLUMN salary_min_npr INT NOT NULL DEFAULT 0")

            if "min_experience" not in job_columns:
                cursor.execute("ALTER TABLE jobs ADD COLUMN min_experience INT NOT NULL DEFAULT 0")
                if "experience_required" in job_columns:
                    cursor.execute("UPDATE jobs SET min_experience = experience_required")

            if "remote_ok" not in job_columns:
                cursor.execute("ALTER TABLE jobs ADD COLUMN remote_ok TINYINT(1) NOT NULL DEFAULT 0")

            # Add columns that older databases are missing (safe to run again).
            upgrades = {
                "companies": {
                    "logo_path": "VARCHAR(255) NULL",
                    "verified": "TINYINT(1) NOT NULL DEFAULT 0",
                    "industry": "VARCHAR(100) NOT NULL DEFAULT ''",
                    "company_size": "VARCHAR(40) NOT NULL DEFAULT ''",
                },
                "jobs": {"deadline": "DATE NULL"},
                "candidate_profiles": {"photo_path": "VARCHAR(255) NULL"},
                "applications": {
                    "interview_date": "VARCHAR(10) NULL",
                    "interview_time": "VARCHAR(8) NULL",
                    "interview_type": "VARCHAR(30) NULL",
                    "interview_location": "VARCHAR(255) NULL",
                    "meeting_link": "VARCHAR(255) NULL",
                    "interview_instructions": "TEXT NULL",
                },
                "job_reports": {
                    "employer_id": "INT NULL",
                    "reporter_id": "INT NULL",
                    "description": "TEXT NULL",
                    "evidence_url": "VARCHAR(500) NOT NULL DEFAULT ''",
                    "admin_notes": "TEXT NULL",
                    "reviewed_by": "INT NULL",
                    "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
                },
            }
            for table, columns in upgrades.items():
                cursor.execute(f"SHOW COLUMNS FROM {table}")
                existing = {row["Field"] for row in cursor.fetchall()}
                for column, definition in columns.items():
                    if column not in existing:
                        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

            cursor.execute(
                """
                INSERT INTO application_status_history (application_id, status, changed_at)
                SELECT a.id, a.status, COALESCE(a.updated_at, a.created_at)
                FROM applications a
                LEFT JOIN application_status_history h ON h.application_id = a.id
                WHERE h.id IS NULL
                """
            )

            _upgrade_legacy_job_report_user_id(cursor)

        click.echo("Initialized MySQL schema in flask_crud.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin_cmd(name: str, email: str, password: str):
        """Create a verified administrator account safely from the CLI."""
        db: Database = app.extensions["db"]
        clean_email = email.strip().lower()
        pw_hash = generate_password_hash(password)
        db.execute(
            """
            INSERT INTO users (name, email, password_hash, role, verified, active)
            VALUES (%s, %s, %s, 'admin', 1, 1)
            ON DUPLICATE KEY UPDATE name = VALUES(name), password_hash = VALUES(password_hash),
            role = 'admin', verified = 1, active = 1
            """,
            (name.strip(), clean_email, pw_hash),
        )
        click.echo(f"Administrator account ready for {clean_email}.")

    return app
