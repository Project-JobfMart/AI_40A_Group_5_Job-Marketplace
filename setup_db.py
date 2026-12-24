import pymysql
from dotenv import dotenv_values
from pymysql.constants import CLIENT

env = dotenv_values(".env")

conn = pymysql.connect(
    host=env.get("DB_HOST", "localhost"),
    user=env.get("DB_USER", "root"),
    password=env["DB_PASSWORD"],
    database=env.get("DB_NAME", "flask_crud"),
    client_flag=CLIENT.MULTI_STATEMENTS,
)

with open("schema.sql", encoding="utf-8") as f:
    sql = f.read()

with conn.cursor() as cur:
    cur.execute(sql)
    while cur.nextset():
        pass

conn.commit()
conn.close()
print("Schema loaded")