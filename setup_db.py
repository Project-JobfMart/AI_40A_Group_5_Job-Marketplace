"""Load schema.sql into the configured MySQL / MariaDB / TiDB database."""

import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from pymysql.constants import CLIENT

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

conn_args = dict(
    host=os.environ.get("DB_HOST") or os.environ.get("MYSQL_HOST", "localhost"),
    port=int(os.environ.get("DB_PORT") or os.environ.get("MYSQL_PORT", "3306")),
    user=os.environ.get("DB_USER") or os.environ.get("MYSQL_USER", "root"),
    password=os.environ.get("DB_PASSWORD") or os.environ.get("MYSQL_PASSWORD", ""),
    database=os.environ.get("DB_NAME") or os.environ.get("MYSQL_DATABASE", "flask_crud"),
    charset="utf8mb4",
    client_flag=CLIENT.MULTI_STATEMENTS,
)

ca_path = os.environ.get("DB_SSL_CA", "")
if ca_path and os.path.exists(ca_path):
    conn_args["ssl"] = {"ca": ca_path}

conn = pymysql.connect(**conn_args)
schema_sql = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")

try:
    with conn.cursor() as cur:
        cur.execute(schema_sql)
        while cur.nextset():
            pass
    conn.commit()
    print(f"Schema loaded into {conn_args['database']}")
finally:
    conn.close()
