
import pymysql
import bcrypt
from app import config


class User:

    @staticmethod
    def get_connection():
        return pymysql.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor
        )

    @staticmethod
    def get_by_email(email):
        connection = User.get_connection()

        try:
            with connection.cursor() as cursor:
                sql = "SELECT * FROM users WHERE email = %s"
                cursor.execute(sql, (email,))
                user = cursor.fetchone()

            return user

        finally:
            connection.close()

    @staticmethod
    def verify_password(password, password_hash):
        if isinstance(password_hash, str):
            password_hash = password_hash.encode("utf-8")

        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash
        )

    @staticmethod
    def get_by_id(user_id):
        connection = User.get_connection()

        try:
            with connection.cursor() as cursor:
                sql = "SELECT id, email, role FROM users WHERE id = %s"
                cursor.execute(sql, (user_id,))
                user = cursor.fetchone()

            return user

        finally:
            connection.close()
