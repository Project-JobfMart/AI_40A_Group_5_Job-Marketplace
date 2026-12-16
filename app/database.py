"""MySQL database access for the JobMart application."""
import pymysql

import config


class Database:
    """Handles all MySQL work for the app."""

    def __init__(self):
        """Nothing to open here: a connection is opened for each query."""

    @staticmethod
    def connect():
        """Open a new MySQL connection for the feature models."""
        return pymysql.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor,
            charset="utf8mb4",
        )

    def __get_connection(self):
        return self.connect()

    def fetch_one(self, query, params=None):
        """Run a query and return ONE result (or None)."""
        connection = self.__get_connection()
        cursor = connection.cursor()
        cursor.execute(query, params)
        result = cursor.fetchone()
        cursor.close()
        connection.close()
        return result

    def fetch_all(self, query, params=None):
        """Run a query and return ALL results as a list."""
        connection = self.__get_connection()
        cursor = connection.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        connection.close()
        return results

    def execute(self, query, params=None):
        """Run a query that changes data (INSERT, UPDATE, DELETE).
        Returns the id of the inserted row (0 for UPDATE/DELETE)."""
        connection = self.__get_connection()
        cursor = connection.cursor()
        cursor.execute(query, params)
        connection.commit()
        last_id = cursor.lastrowid
        cursor.close()
        connection.close()
        return last_id

    def create_user(self, name, email, password_hash, role, company_name=None):
        """Create a user and, for employers, the matching company profile atomically."""
        connection = self.__get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (name, email, password, role, email_verified) "
                    "VALUES (%s, %s, %s, %s, 0)",
                    (name, email, password_hash, role),
                )
                user_id = cursor.lastrowid
                if role == "employer":
                    cursor.execute(
                        "INSERT INTO company_profiles (user_id, company_name) "
                        "VALUES (%s, %s)",
                        (user_id, company_name),
                    )
            connection.commit()
            return user_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def update_application_status(self, application_id, status, changed_by):
        """Save the new status and its history row together."""
        connection = self.__get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE applications SET status = %s, status_updated_at = NOW() "
                    "WHERE id = %s",
                    (status, application_id),
                )
                cursor.execute(
                    "INSERT INTO application_status_history "
                    "(application_id, status, changed_by) VALUES (%s, %s, %s)",
                    (application_id, status, changed_by),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def close(self):
        """Kept so existing code can call db.close(). Each query already
        closes its own connection, so there is nothing left to close."""

    # ── Tables ──────────────────────────────────────────────

    @staticmethod
    def create_tables():
        """Create all tables (if missing) and the first admin account.
        Static method: called on the class, no object needed."""
        db = Database()

        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(150) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role ENUM('candidate', 'employer', 'admin') NOT NULL DEFAULT 'candidate',
                email_verified TINYINT(1) NOT NULL DEFAULT 0,
                verify_token VARCHAR(64) NULL,
                reset_token VARCHAR(64) NULL,
                reset_expires DATETIME NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS cvs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                original_name VARCHAR(255) NOT NULL,
                stored_name VARCHAR(100) NOT NULL UNIQUE,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS candidate_profiles (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                headline VARCHAR(150) NULL,
                phone VARCHAR(30) NULL,
                location VARCHAR(100) NULL,
                education VARCHAR(150) NULL,
                experience_years INT NOT NULL DEFAULT 0,
                bio TEXT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS candidate_skills (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                skill VARCHAR(60) NOT NULL,
                level ENUM('Beginner', 'Intermediate', 'Advanced') NOT NULL DEFAULT 'Beginner',
                UNIQUE KEY uq_user_skill (user_id, skill),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS company_profiles (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                company_name VARCHAR(150) NOT NULL,
                industry VARCHAR(100) NULL,
                company_size VARCHAR(30) NULL,
                website VARCHAR(200) NULL,
                location VARCHAR(100) NULL,
                description TEXT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        company_columns = {
            column["Field"] for column in db.fetch_all("SHOW COLUMNS FROM company_profiles")
        }
        if "name" in company_columns or "size" in company_columns:
            company_migration = []
            if "name" in company_columns and "company_name" not in company_columns:
                company_migration.append(
                    "CHANGE COLUMN `name` `company_name` VARCHAR(150) NOT NULL"
                )
            if "size" in company_columns and "company_size" not in company_columns:
                company_migration.append(
                    "CHANGE COLUMN `size` `company_size` VARCHAR(30) NULL"
                )
            if "industry" in company_columns:
                company_migration.append("MODIFY COLUMN `industry` VARCHAR(100) NULL")
            if "location" in company_columns:
                company_migration.append("MODIFY COLUMN `location` VARCHAR(150) NULL")
            if "website" in company_columns:
                company_migration.append(
                    "MODIFY COLUMN `website` VARCHAR(255) NULL DEFAULT ''"
                )
            if "description" in company_columns:
                company_migration.append("MODIFY COLUMN `description` TEXT NULL")
            if company_migration:
                db.execute(
                    "ALTER TABLE company_profiles " + ", ".join(company_migration)
                )

        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                employer_id INT NOT NULL,
                title VARCHAR(150) NOT NULL,
                description TEXT NOT NULL,
                location VARCHAR(100) NOT NULL,
                job_type ENUM('Full-time', 'Part-time', 'Contract', 'Internship', 'Remote') NOT NULL,
                experience_required INT NOT NULL DEFAULT 0,
                education VARCHAR(100) NULL,
                skills_required VARCHAR(255) NULL,
                salary_range VARCHAR(60) NULL,
                status ENUM('open', 'closed') NOT NULL DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (employer_id) REFERENCES users(id) ON DELETE CASCADE,
                INDEX idx_status_created (status, created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                job_id INT NOT NULL,
                candidate_id INT NOT NULL,
                status ENUM('Pending', 'Shortlisted', 'Rejected') NOT NULL DEFAULT 'Pending',
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status_updated_at DATETIME NULL,
                UNIQUE KEY uq_job_candidate (job_id, candidate_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (candidate_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS application_status_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                application_id INT NOT NULL,
                status ENUM('Shortlisted', 'Rejected') NOT NULL,
                changed_by INT NOT NULL,
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # First admin account (only if there is no admin yet).
        # ADMIN_PASSWORD_HASH is the stored (hashed) form of "admin123".
        ADMIN_PASSWORD_HASH = (
            "pbkdf2:sha256:1000000$npNW7UoBxsfumRQt$"
            "1217f163b5b0979b2186df3ea3919a488a1ddabb062498623771befa7084b3c4"
        )
        if not db.fetch_one("SELECT id FROM users WHERE role = 'admin' LIMIT 1"):
            db.execute(
                "INSERT INTO users (name, email, password, role, email_verified) "
                "VALUES (%s, %s, %s, 'admin', 1)",
                ("Admin", "admin@example.com", ADMIN_PASSWORD_HASH),
            )
            )
