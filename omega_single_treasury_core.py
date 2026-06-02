import sqlite3
from decimal import Decimal

DB = "omega_bank.db"
MASTER = "GENESIS"

def get_balance(wallet):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT SUM(
            CASE WHEN direction='CREDIT' THEN amount ELSE -amount END
        )
        FROM ledger_events
        WHERE wallet_id=?
    """, (wallet,))

    result = cur.fetchone()[0]
    conn.close()

    return Decimal(result or 0)

def treasury_report():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("SELECT DISTINCT wallet_id FROM ledger_events")
    wallets = [w[0] for w in cur.fetchall()]

    print("🏦 OMEGA SINGLE TREASURY VIEW\n")

    total = Decimal("0")

    for w in wallets:
        bal = get_balance(w)
        total += bal
        print(f"{w} → {bal}")

    print("\n💰 TOTAL SYSTEM LIABILITY:", total)
    print("🧬 MASTER TREASURY:", MASTER)

if __name__ == "__main__":
    treasury_report()
