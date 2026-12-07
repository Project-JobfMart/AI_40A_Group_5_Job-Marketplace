import os
import sqlite3

import pymysql

import config


class Database:
    def __init__(self):
        # Private connection - hidden from outside code
        backend = os.environ.get("DATABASE_BACKEND", "sqlite").strip().lower()
        if backend == "sqlite":
            self.__sqlite = True
            database_path = os.path.abspath(
                os.environ.get("SQLITE_DATABASE", "jobmart.db")
            )
            os.makedirs(os.path.dirname(database_path), exist_ok=True)
            self.__connection = sqlite3.connect(database_path)
            self.__connection.row_factory = sqlite3.Row
        elif backend == "mysql":
            self.__sqlite = False
            self.__connection = pymysql.connect(
                host=config.MYSQL_HOST,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE,
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=3,
            )
        else:
            raise ValueError("DATABASE_BACKEND must be 'sqlite' or 'mysql'.")

    def __prepare(self, query):
        return query.replace("%s", "?") if self.__sqlite else query

    def fetch_one(self, query, params=None):
        """Run a SELECT and return ONE row (or None)."""
        cursor = self.__connection.cursor()
        cursor.execute(self.__prepare(query), params or ())
        result = cursor.fetchone()
        cursor.close()
        return dict(result) if self.__sqlite and result is not None else result

    def fetch_all(self, query, params=None):
        """Run a SELECT and return ALL rows as a list."""
        cursor = self.__connection.cursor()
        cursor.execute(self.__prepare(query), params or ())
        results = cursor.fetchall()
        cursor.close()
        return [dict(row) for row in results] if self.__sqlite else results

    def execute(self, query, params=None):
        """Run INSERT, UPDATE, or DELETE."""
        cursor = self.__connection.cursor()
        cursor.execute(self.__prepare(query), params or ())
        self.__connection.commit()
        cursor.close()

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
                        created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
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
                        created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE KEY ux_users_email (email)
                    )
                    """
                )
        finally:
            db.close()
