import sys
import sqlite3
from decimal import Decimal
from omega_wallet_resolver_patch import resolve_wallet

DB = "omega_bank.db"

def cmd_send(from_id, to_id, amount):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    amount = Decimal(str(amount))

    from_wallet = resolve_wallet(cur, from_id)
    to_wallet = resolve_wallet(cur, to_id)

    tx_id = f"TX_{__import__('uuid').uuid4()}"

    # debit sender
    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id)
        VALUES (?, 'DEBIT', ?, ?)
    """, (from_wallet, amount, tx_id))

    # credit receiver
    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id)
        VALUES (?, 'CREDIT', ?, ?)
    """, (to_wallet, amount, tx_id))

    conn.commit()
    conn.close()

    print("🔁 SENT", float(amount))
    print("FROM:", from_wallet)
    print("TO:", to_wallet)
    print("TX:", tx_id)


if __name__ == "__main__":
    cmd_send(sys.argv[1], sys.argv[2], sys.argv[3])
