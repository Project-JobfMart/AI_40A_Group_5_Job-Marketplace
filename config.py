# All configuration lives here. Environment variables override the defaults,
# so tests (and production) can change settings without editing code.
import os

# Flask Settings
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-key")

# MySQL Database Settings
MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "root")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "flask_crud")
