import sqlite3

DB = "omega_bank.db"

def get_conn():
    return sqlite3.connect(DB)

def post_to_ledger(tx, direction="CREDIT"):
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ledger_postings (
            posting_id TEXT PRIMARY KEY,
            event_id TEXT,
            account_type TEXT,
            account_id TEXT,
            direction TEXT,
            amount REAL,
            created_at REAL
        )
    """)

    cur.execute("""
        INSERT INTO ledger_postings (
            posting_id, event_id, account_type, account_id, direction, amount, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        str(__import__("uuid").uuid4()),
        tx["event_id"],
        "TREASURY",
        "THOMAS_LEE_HARVEY_TREASURY_ID",
        direction,
        tx["amount"],
        tx["timestamp"]
    ))

    conn.commit()
    conn.close()

    return True
