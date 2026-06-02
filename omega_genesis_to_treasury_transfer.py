import sqlite3
import uuid
from datetime import datetime

DB = "omega_bank.db"

def transfer(from_wallet, to_wallet, amount):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    tx_id = str(uuid.uuid4())

    # DOUBLE ENTRY LEDGER (REAL)
    cur.execute("""
        INSERT INTO ledger (id, wallet_id, direction, amount, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (tx_id, from_wallet, "DEBIT", amount, datetime.utcnow()))

    cur.execute("""
        INSERT INTO ledger (id, wallet_id, direction, amount, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (str(uuid.uuid4()), to_wallet, "CREDIT", amount, datetime.utcnow()))

    conn.commit()
    conn.close()

    print("\n💸 TRANSFER COMPLETE")
    print("FROM:", from_wallet)
    print("TO:", to_wallet)
    print("AMOUNT:", amount)

if __name__ == "__main__":
    # replace these with real IDs after genesis run
    print("Run with: transfer(genesis_id, treasury_id, amount)")

