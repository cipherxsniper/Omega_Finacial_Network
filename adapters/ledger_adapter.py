import psycopg2
import os

DB = os.getenv("OMEGA_LEDGER_DSN", "dbname=omega_ledger")


def conn():
    return psycopg2.connect(DB)


def ledger_status():
    return {"ledger": "ONLINE"}


def ledger_entries():
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT COUNT(*) FROM ledger_entries;")
    count = cur.fetchone()[0]

    cur.execute("SELECT MIN(created_at), MAX(created_at) FROM ledger_entries;")
    min_t, max_t = cur.fetchone()

    return {
        "ledger_entries": count,
        "oldest": str(min_t),
        "newest": str(max_t)
    }
