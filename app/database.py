import pymysql

import config


class Database:
    def __init__(self):
        # Private connection - hidden from outside code
        self.__connection = self._connect_mysql()

    @property
    def is_sqlite(self):
        """Kept so older code that checks it still works. Always False now."""
        return False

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
        cursor.execute(query, params or ())
        result = cursor.fetchone()
        cursor.close()
        return result

    def fetch_all(self, query, params=None):
        """Run a SELECT and return ALL rows as a list."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params or ())
        results = cursor.fetchall()
        cursor.close()
        return results

    def execute(self, query, params=None):
        """Run INSERT, UPDATE, or DELETE. Returns the number of rows changed."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params or ())
        self.__connection.commit()
        rowcount = cursor.rowcount
        cursor.close()
        return rowcount

    def close(self):
        """Close the database connection."""
        self.__connection.close()

    @classmethod
    def create_tables(cls):
        """Create the users and auth_codes tables if they don't exist."""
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
        finally:
            db.close()