import uuid
import hashlib
import sqlite3
from datetime import datetime, timezone

DB = "omega_bank.db"

def sha256(data):
    return hashlib.sha256(str(data).encode()).hexdigest()

def ensure_wallet_table(cur):
    cur.execute("""
    CREATE TABLE IF NOT EXISTS wallets (
        id TEXT PRIMARY KEY,
        name TEXT,
        created_at TEXT
    )
    """)

def create_genesis_wallet():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    ensure_wallet_table(cur)

    genesis_id = str(uuid.uuid4())

    cur.execute("""
        INSERT INTO wallets (id, name, created_at)
        VALUES (?, ?, ?)
    """, (
        genesis_id,
        "OMEGA_GENESIS_ROOT",
        datetime.now(timezone.utc).isoformat()
    ))

    conn.commit()
    conn.close()

    print("\n🧬 GENESIS WALLET CREATED")
    print("ID:", genesis_id)

    return genesis_id

if __name__ == "__main__":
    create_genesis_wallet()

