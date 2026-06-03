import sqlite3

DB = "omega_bank.db"

def bootstrap():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    # WALLET TABLE (CRITICAL FIX)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS wallets (
        id TEXT PRIMARY KEY,
        name TEXT UNIQUE,
        created_at TEXT
    )
    """)

    # LEDGER TABLE SAFETY (DO NOT DROP, ONLY ENSURE)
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

    conn.commit()
    conn.close()

    print("✅ SCHEMA BOOTSTRAPPED SAFELY")

if __name__ == "__main__":
    bootstrap()
