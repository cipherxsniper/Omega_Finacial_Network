import sqlite3
from datetime import datetime

DB = "omega_bank.db"


def post_ledger(tx, direction="DEBIT"):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ledger_postings (
            event_id TEXT,
            amount REAL,
            direction TEXT,
            recipient TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        INSERT INTO ledger_postings
        (event_id, amount, direction, recipient, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        tx["event_id"],
        tx["amount"],
        direction,
        tx.get("recipient"),
        datetime.utcnow().isoformat()
    ))

    conn.commit()
    conn.close()


def get_balance(user_id):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT SUM(
            CASE WHEN direction='CREDIT' THEN amount ELSE -amount END
        ) FROM ledger_postings
    """)

    val = cur.fetchone()[0] or 0
    conn.close()

    return {"balance": float(val)}


def get_history(user_id):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT * FROM ledger_postings ORDER BY created_at DESC LIMIT 50
    """)

    rows = cur.fetchall()
    conn.close()

    return rows
