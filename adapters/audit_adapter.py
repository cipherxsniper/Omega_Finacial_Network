import psycopg2
import os

def _conn():
    db = os.getenv("OMEGA_LEDGER_DSN", "dbname=omega_ledger")
    return psycopg2.connect(db)

def audit_status():
    try:
        c = _conn()
        cur = c.cursor()

        cur.execute("SELECT COUNT(*) FROM ledger_entries;")
        count = cur.fetchone()[0]

        cur.execute("SELECT MIN(created_at), MAX(created_at) FROM ledger_entries;")
        oldest, newest = cur.fetchone()

        return {
            "audit": "ONLINE",
            "ledger_entries": count,
            "oldest": str(oldest),
            "newest": str(newest)
        }

    except Exception as e:
        return {
            "audit": "ERROR",
            "error": str(e)
        }
