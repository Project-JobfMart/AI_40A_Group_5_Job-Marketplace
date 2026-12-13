class SearchModel:
    def __init__(self, connect):
        self.connect = connect  # callable returning a pymysql DictCursor connection

    def search(self, keyword, limit, offset):
        # LIKE keeps partial words working; escape its wildcards
        safe = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{safe}%"
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, title, location FROM jobs "
                    "WHERE status = 'open' AND (title LIKE %s OR description LIKE %s) "
                    "ORDER BY id DESC LIMIT %s OFFSET %s",
                    (pattern, pattern, limit, offset),
                )
                return cur.fetchall()
        finally:
            conn.close()
