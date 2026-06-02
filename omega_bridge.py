import os
import psycopg2
import os.path
import glob

DB_NAME = os.getenv("OMEGA_DB", "omega_bank")
DB_USER = os.getenv("OMEGA_DB_USER", "omega")
DB_PASS = os.getenv("OMEGA_DB_PASS", "")
DB_HOST = os.getenv("OMEGA_DB_HOST", "localhost")
DB_PORT = os.getenv("OMEGA_DB_PORT", "5432")


def conn():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        host=DB_HOST,
        port=DB_PORT
    )


# =========================
# BANK LAYER (omega_bank#)
# =========================

def get_accounts():
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT id, name, type FROM accounts ORDER BY id;")
    rows = cur.fetchall()
    cur.close()
    c.close()
    return rows


def get_balances():
    c = conn()
    cur = c.cursor()
    cur.execute("""
        SELECT wallet_id,
               SUM(CASE WHEN direction='CREDIT' THEN amount ELSE 0 END)
             - SUM(CASE WHEN direction='DEBIT' THEN amount ELSE 0 END) AS balance
        FROM ledger_entries
        GROUP BY wallet_id
        ORDER BY balance DESC;
    """)
    rows = cur.fetchall()
    cur.close()
    c.close()
    return rows


def ledger_last(limit=20):
    c = conn()
    cur = c.cursor()
    cur.execute("""
        SELECT id, wallet_id, direction, amount, created_at
        FROM ledger_entries
        ORDER BY created_at DESC
        LIMIT %s;
    """, (limit,))
    rows = cur.fetchall()
    cur.close()
    c.close()
    return rows


# =========================
# LEDGER LAYER (omega_ledger#)
# =========================

def raw_tables():
    c = conn()
    cur = c.cursor()
    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema='public'
        ORDER BY table_name;
    """)
    rows = [r[0] for r in cur.fetchall()]
    cur.close()
    c.close()
    return rows


def table_preview(table):
    c = conn()
    cur = c.cursor()
    cur.execute(f"SELECT * FROM {table} LIMIT 10;")
    rows = cur.fetchall()
    cur.close()
    c.close()
    return rows


# =========================
# FILESYSTEM LAYER (omega_cd#)
# =========================

def scan_cd():
    roots = [
        os.path.expanduser("~/Omega-Production"),
        os.path.expanduser("~/Omega-Production/omega_bank")
    ]

    out = []

    for root in roots:
        if not os.path.exists(root):
            continue

        for path in glob.glob(root + "/**/*", recursive=True):
            if os.path.isfile(path):
                try:
                    size = os.path.getsize(path)
                    out.append((path, size))
                except:
                    pass

    return out
