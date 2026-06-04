#!/usr/bin/env python3

import subprocess
import psycopg2
import time

LEDGER_DB = "omega_ledger"
BANK_DB = "omega_bank"

LEDGER_QUERY = """
SELECT account, balance
FROM account_balance_snapshot;
"""

BANK_UPDATE = """
UPDATE wallets w
SET balance = %s
WHERE w.account_id = %s;
"""

def fetch_ledger_snapshot():
    cmd = [
        "psql", "-d", LEDGER_DB, "-t", "-A",
        "-F", "|",
        "-c", "SELECT account, balance FROM account_balance_snapshot;"
    ]
    result = subprocess.check_output(cmd).decode().strip().split("\n")

    parsed = []
    for row in result:
        if "|" in row:
            acc, bal = row.split("|")
            parsed.append((acc.strip(), float(bal.strip())))
    return parsed


def sync_to_bank(snapshot):
    conn = psycopg2.connect(dbname=BANK_DB)
    cur = conn.cursor()

    for account, balance in snapshot:
        cur.execute("""
            UPDATE wallets w
            SET balance = %s
            FROM accounts a
            WHERE a.id::text = %s
            AND w.account_id = a.id;
        """, (balance, account))

    conn.commit()
    cur.close()
    conn.close()


def run_loop():
    print("🚀 Omega Reconciler Daemon Started")

    while True:
        try:
            snapshot = fetch_ledger_snapshot()
            sync_to_bank(snapshot)
            print(f"✅ Synced {len(snapshot)} accounts")
        except Exception as e:
            print("❌ Error:", e)

        time.sleep(15)


if __name__ == "__main__":
    run_loop()
