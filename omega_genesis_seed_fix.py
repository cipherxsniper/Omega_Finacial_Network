import sqlite3
import uuid
from datetime import datetime, timezone

DB = "omega_bank.db"

GENESIS_NAME = "OMEGA_GENESIS_ROOT"

def ensure_genesis():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    # ensure table exists
    cur.execute("""
    CREATE TABLE IF NOT EXISTS wallets (
        id TEXT PRIMARY KEY,
        name TEXT UNIQUE,
        created_at TEXT
    )
    """)

    # check if genesis exists
    cur.execute("SELECT id FROM wallets WHERE name = ?", (GENESIS_NAME,))
    row = cur.fetchone()

    if row:
        print("🧬 GENESIS EXISTS:", row[0])
        conn.close()
        return row[0]

    genesis_id = str(uuid.uuid4())

    cur.execute("""
        INSERT INTO wallets (id, name, created_at)
        VALUES (?, ?, ?)
    """, (
        genesis_id,
        GENESIS_NAME,
        datetime.now(timezone.utc).isoformat()
    ))

    conn.commit()
    conn.close()

    print("\n🧬 GENESIS CREATED")
    print("ID:", genesis_id)

    return genesis_id

if __name__ == "__main__":
    ensure_genesis()
