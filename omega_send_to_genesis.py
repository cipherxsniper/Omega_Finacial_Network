import sqlite3
import uuid
from decimal import Decimal
from datetime import datetime, timezone

DB = "omega_bank.db"

GENESIS_NAME = "OMEGA_GENESIS_ROOT"

def ensure_schema(cur):
    cur.execute("""
    CREATE TABLE IF NOT EXISTS wallets (
        id TEXT PRIMARY KEY,
        name TEXT UNIQUE,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ledger_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wallet_id TEXT,
        direction TEXT,
        amount REAL,
        tx_id TEXT,
        created_at REAL
    )
    """)

def get_genesis_wallet(cur):
    ensure_schema(cur)

    cur.execute("SELECT id FROM wallets WHERE name = ?", (GENESIS_NAME,))
    row = cur.fetchone()

    if not row:
        raise Exception("Genesis wallet not found. Run genesis bootstrap first.")

    return row[0]

def post_transfer(cur, from_wallet, to_wallet, amount, tx_id):
    ts = datetime.now(timezone.utc).timestamp()

    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
        VALUES (?, 'DEBIT', ?, ?, ?)
    """, (from_wallet, float(amount), tx_id, ts))

    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
        VALUES (?, 'CREDIT', ?, ?, ?)
    """, (to_wallet, float(amount), tx_id, ts))

def run_transfer(from_wallet, amount):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    ensure_schema(cur)

    genesis_wallet = get_genesis_wallet(cur)

    tx_id = f"GENESIS_TX_{uuid.uuid4()}"

    post_transfer(cur, from_wallet, genesis_wallet, Decimal(str(amount)), tx_id)

    conn.commit()
    conn.close()

    print("\n🔁 TRANSFER COMPLETE")
    print("FROM:", from_wallet)
    print("TO:", genesis_wallet)
    print("AMOUNT:", amount)
    print("TX:", tx_id)

if __name__ == "__main__":
    run_transfer("OMEGA_TREASURY", 100.00)
