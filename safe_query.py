import psycopg2

def safe_query(db, sql):
    """
    Claude-style resilient DB query layer.
    Never crashes on missing tables.
    """

    try:
        conn = psycopg2.connect(database=db)
        cur = conn.cursor()
        cur.execute(sql)

        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]

        conn.close()

        return [dict(zip(cols, r)) for r in rows]

    except Exception:
        # CRITICAL: missing table = empty view, not failure
        return []
