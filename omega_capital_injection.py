import sqlite3
from datetime import datetime, timezone
import uuid

DB = "omega_bank.db"

CAPITAL_WALLET = "GENESIS"

def inject(amount):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    ts = datetime.now(timezone.utc).timestamp()
    tx = f"CAPITAL_{uuid.uuid4()}"

    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
        VALUES (?, 'CREDIT', ?, ?, ?)
    """, (CAPITAL_WALLET, amount, tx, ts))

    conn.commit()
    conn.close()

    print("🏦 CAPITALIZATION EVENT COMPLETE")
    print(f"WALLET: {CAPITAL_WALLET}")
    print(f"AMOUNT: {amount}")
    print(f"TX: {tx}")

if __name__ == "__main__":
    inject(56000000000.00)
