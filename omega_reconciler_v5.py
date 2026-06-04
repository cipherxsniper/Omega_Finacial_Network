import time
from omega_db import connect
from omega_ledger_query import LEDGER_BALANCES_SQL

def run_reconciliation(cur):
    cur.execute(LEDGER_BALANCES_SQL)
    rows = cur.fetchall()

    drift_count = 0

    for account, balance in rows:
        if not account:
            continue

        cur.execute("""
            SELECT balance FROM wallet_projections
            WHERE account_id = %s
        """, (account,))

        proj = cur.fetchone()

        if not proj:
            continue

        drift = float(balance) - float(proj[0])

        if abs(drift) > 0.01:
            drift_count += 1
            print(f"⚠️ DRIFT {account}: {drift}")

    print(f"✅ reconciliation complete | drift_count={drift_count}")

def run():
    conn = connect("omega_ledger")
    conn.autocommit = True
    cur = conn.cursor()

    while True:
        run_reconciliation(cur)
        time.sleep(5)

if __name__ == "__main__":
    print("🧠 Omega v5 Reconciler STARTED")
    run()
