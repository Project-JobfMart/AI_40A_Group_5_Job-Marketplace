import pymysql

import config


class Database:
    def __init__(self):
        # Private connection - hidden from outside code
        self.__connection = pymysql.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor,
        )

    def fetch_one(self, query, params=None):
        """Run a SELECT and return ONE row (or None)."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        result = cursor.fetchone()
        cursor.close()
        return result

    def fetch_all(self, query, params=None):
        """Run a SELECT and return ALL rows as a list."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        return results

    def execute(self, query, params=None):
        """Run INSERT, UPDATE, or DELETE."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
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
