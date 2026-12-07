import os

# Flask Settings
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-key")

# MySQL Database Settings
MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = "root"
MYSQL_DATABASE = "flask_crud"
