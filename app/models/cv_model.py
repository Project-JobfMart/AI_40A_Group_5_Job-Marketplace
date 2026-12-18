class CVModel:
    def __init__(self, connect):
        self.connect = connect  # callable returning a pymysql connection

    def save(self, user_id, original_name, stored_name):
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO cvs (user_id, original_name, stored_name) "
                    "VALUES (%s, %s, %s)",
                    (user_id, original_name, stored_name),
                )
                new_id = cur.lastrowid
            conn.commit()
            return new_id
        finally:
            conn.close()
