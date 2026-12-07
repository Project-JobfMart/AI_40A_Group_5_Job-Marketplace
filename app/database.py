import os
import sqlite3

import pymysql

import config


class Database:
    def __init__(self):
        # Private connection - hidden from outside code
        backend = os.environ.get("DATABASE_BACKEND", "").strip().lower()
        if backend == "sqlite":
            self.__sqlite = True
            database_path = os.path.abspath(
                os.environ.get(
                    "SQLITE_DATABASE",
                    getattr(config, "SQLITE_DATABASE", "jobmart.db"),
                )
            )
            os.makedirs(os.path.dirname(database_path), exist_ok=True)
            self.__connection = sqlite3.connect(database_path)
            self.__connection.row_factory = sqlite3.Row
        elif backend == "mysql":
            self.__sqlite = False
            self.__connection = self._connect_mysql()
        elif not backend:
            try:
                self.__sqlite = False
                self.__connection = self._connect_mysql()
            except pymysql.MySQLError:
                # Keep local development usable when MySQL is not configured.
                self.__sqlite = True
                database_path = os.path.abspath(
                    os.environ.get(
                        "SQLITE_DATABASE",
                        getattr(config, "SQLITE_DATABASE", "jobmart.db"),
                    )
                )
                os.makedirs(os.path.dirname(database_path), exist_ok=True)
                self.__connection = sqlite3.connect(database_path)
                self.__connection.row_factory = sqlite3.Row
        else:
            raise ValueError("DATABASE_BACKEND must be 'sqlite' or 'mysql'.")

    @property
    def is_sqlite(self):
        return self.__sqlite

    def __prepare(self, query):
        if self.__sqlite:
            return query.replace("%s", "?")
        return query

    def __row(self, row):
        if self.__sqlite and row is not None:
            return dict(row)
        return row

    @staticmethod
    def _connect_mysql():
        return pymysql.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=3,
        )

    def fetch_one(self, query, params=None):
        """Run a SELECT and return ONE row (or None)."""
        cursor = self.__connection.cursor()
        cursor.execute(self.__prepare(query), params or ())
        result = cursor.fetchone()
        cursor.close()
        return self.__row(result)

    def fetch_all(self, query, params=None):
        """Run a SELECT and return ALL rows as a list."""
        cursor = self.__connection.cursor()
        cursor.execute(self.__prepare(query), params or ())
        results = cursor.fetchall()
        cursor.close()
        if self.__sqlite:
            return [dict(row) for row in results]
        return results

    def execute(self, query, params=None):
        """Run INSERT, UPDATE, or DELETE."""
        cursor = self.__connection.cursor()
        cursor.execute(self.__prepare(query), params or ())
        self.__connection.commit()
        rowcount = cursor.rowcount
        cursor.close()
        return rowcount

    def close(self):
        """Close the database connection."""
        self.__connection.close()

    @classmethod
    def create_tables(cls):
        """Create the users table if it doesn't exist."""
        db = cls()
        try:
            if db.__sqlite:
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id            INTEGER PRIMARY KEY AUTOINCREMENT,
                        name          VARCHAR(100)  NOT NULL,
                        email         VARCHAR(254)  NOT NULL UNIQUE,
                        password      VARCHAR(255)  NOT NULL,
                        role          VARCHAR(20)   NOT NULL DEFAULT 'candidate',
                        company_name  VARCHAR(120)  NULL,
                        is_verified   INTEGER       NOT NULL DEFAULT 1,
                        created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                user_columns = db.fetch_all("PRAGMA table_info(users)")
                if not any(column["name"] == "is_verified" for column in user_columns):
                    db.execute(
                        "ALTER TABLE users ADD COLUMN is_verified INTEGER NOT NULL DEFAULT 1"
                    )
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS auth_codes (
                        user_id     INTEGER NOT NULL,
                        purpose     VARCHAR(32) NOT NULL,
                        code_hash   VARCHAR(255) NOT NULL,
                        sent_at     BIGINT NOT NULL,
                        expires_at  BIGINT NOT NULL,
                        attempts    INTEGER NOT NULL DEFAULT 0,
                        PRIMARY KEY (user_id, purpose),
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                    """
                )
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS company_profiles (
                        user_id     INTEGER PRIMARY KEY,
                        name        VARCHAR(100) NOT NULL,
                        industry    VARCHAR(100) NOT NULL,
                        size        VARCHAR(20) NOT NULL,
                        location    VARCHAR(150) NOT NULL,
                        website     VARCHAR(255) NOT NULL DEFAULT '',
                        description TEXT NOT NULL,
                        updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id)
                    )
                    """
                )
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS candidate_profiles (
                        user_id     INTEGER PRIMARY KEY,
                        headline    VARCHAR(200) NOT NULL,
                        education   TEXT NOT NULL,
                        experience  TEXT NOT NULL,
                        location    VARCHAR(150) NOT NULL,
                        preferences VARCHAR(500) NOT NULL,
                        updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id)
                    )
                    """
                )
            else:
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id            INT AUTO_INCREMENT PRIMARY KEY,
                        name          VARCHAR(100)  NOT NULL,
                        email         VARCHAR(254)  NOT NULL,
                        password      VARCHAR(255)  NOT NULL,
                        role          VARCHAR(20)   NOT NULL DEFAULT 'candidate',
                        company_name  VARCHAR(120)  NULL,
                        is_verified   TINYINT(1)    NOT NULL DEFAULT 1,
                        created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE KEY ux_users_email (email)
                    )
                    """
                )
                user_columns = db.fetch_all("SHOW COLUMNS FROM users")
                if not any(column["Field"] == "is_verified" for column in user_columns):
                    db.execute(
                        "ALTER TABLE users ADD COLUMN is_verified TINYINT(1) NOT NULL DEFAULT 1"
                    )
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS auth_codes (
                        user_id     INT NOT NULL,
                        purpose     VARCHAR(32) NOT NULL,
                        code_hash   VARCHAR(255) NOT NULL,
                        sent_at     BIGINT NOT NULL,
                        expires_at  BIGINT NOT NULL,
                        attempts    INT NOT NULL DEFAULT 0,
                        PRIMARY KEY (user_id, purpose),
                        CONSTRAINT fk_auth_codes_user
                            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                    """
                )
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS company_profiles (
                        user_id     INT PRIMARY KEY,
                        name        VARCHAR(100) NOT NULL,
                        industry    VARCHAR(100) NOT NULL,
                        size        VARCHAR(20) NOT NULL,
                        location    VARCHAR(150) NOT NULL,
                        website     VARCHAR(255) NOT NULL DEFAULT '',
                        description TEXT NOT NULL,
                        updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id)
                    )
                    """
                )
                db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS candidate_profiles (
                        user_id     INT PRIMARY KEY,
                        headline    VARCHAR(200) NOT NULL,
                        education   TEXT NOT NULL,
                        experience  TEXT NOT NULL,
                        location    VARCHAR(150) NOT NULL,
                        preferences VARCHAR(500) NOT NULL,
                        updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id)
                    )
                    """
                )
        finally:
            db.close()
