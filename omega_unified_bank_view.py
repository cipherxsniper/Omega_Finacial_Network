import sqlite3
from decimal import Decimal

DB = "omega_bank.db"

def run():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT wallet_id, direction, amount
        FROM ledger_events
    """)

    rows = cur.fetchall()

    balances = {}

    for wallet_id, direction, amount in rows:
        balances.setdefault(wallet_id, Decimal("0"))

        if direction == "CREDIT":
            balances[wallet_id] += Decimal(str(amount))
        else:
            balances[wallet_id] -= Decimal(str(amount))

    print("\n🏦 OMEGA UNIFIED BANK STATE")
    print("=" * 60)

    for w, bal in sorted(balances.items()):
        print(f"{w} -> {bal}")

    conn.close()

if __name__ == "__main__":
    run()

