from omega_sql_guard import normalize_sql

class SafeCursor:
    def __init__(self, cur):
        self.cur = cur

    def execute(self, query, params=None):
        query = normalize_sql(query)

        if params:
            return self.cur.execute(query, params)
        return self.cur.execute(query)

    def fetchone(self):
        return self.cur.fetchone()

    def fetchall(self):
        return self.cur.fetchall()
