from app.database import Database

db = Database()

# 1. Simple query
print(db.fetch_one("SELECT 1 AS ok"))

# 2. Parameterized query: the value is passed separately
print(db.fetch_one("SELECT %s AS name", ("Ali",)))

# 3. Private connection: outside code cannot reach it
try:
    print(db.__connection)
except AttributeError:
    print("Cannot access __connection - it is private!")

db.close()
