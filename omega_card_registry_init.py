import sqlite3

DB = "omega_bank.db"

def init_card_registry():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS cards (
            card_id TEXT PRIMARY KEY,
            stripe_card_id TEXT,
            treasury_account TEXT,
            status TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_card_registry()
    print("✔ CARD REGISTRY INITIALIZED")
