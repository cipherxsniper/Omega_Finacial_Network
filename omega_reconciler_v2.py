#!/usr/bin/env python3

import psycopg2
import time
import logging
from datetime import datetime

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

LEDGER_DB = {
    "dbname": "omega_ledger",
    "user": "postgres",
    "password": "",
    "host": "localhost",
    "port": 5432
}

BANK_DB = {
    "dbname": "omega_bank",
    "user": "postgres",
    "password": "",
    "host": "localhost",
    "port": 5432
}

RECONCILE_INTERVAL = 5  # seconds

logging.basicConfig(
    level=logging.INFO,
    format="🧠 [%(asctime)s] %(message)s"
)

# ─────────────────────────────────────────────
# DB CONNECTIONS
# ─────────────────────────────────────────────

def connect(db_config):
    return psycopg2.connect(**db_config)

# ─────────────────────────────────────────────
# LEDGER READ
# ─────────────────────────────────────────────

def fetch_balances():
    conn = connect(LEDGER_DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT account, balance
        FROM account_balance_snapshot
    """)

    rows = cur.fetchall()
    conn.close()

    return {r[0]: float(r[1]) for r in rows}

# ─────────────────────────────────────────────
# BANK UPDATE
# ─────────────────────────────────────────────

def reconcile_wallets(balances):
    conn = connect(BANK_DB)
    cur = conn.cursor()

    updated = 0
    missing = []

    for account, balance in balances.items():

        cur.execute("""
            SELECT id FROM accounts WHERE id::text = %s
        """, (account,))

        row = cur.fetchone()

        if not row:
            missing.append(account)
            continue

        account_id = row[0]

        cur.execute("""
            UPDATE wallets
            SET available_balance = %s,
                settled_balance = %s
            WHERE account_id = %s
        """, (balance, balance, account_id))

        updated += 1

    conn.commit()
    conn.close()

    return updated, missing

# ─────────────────────────────────────────────
# MAIN LOOP
# ─────────────────────────────────────────────

def run():
    logging.info("🚀 Omega Reconciler v2 STARTED")

    while True:
        try:
            balances = fetch_balances()

            updated, missing = reconcile_wallets(balances)

            logging.info(f"✔ Reconciled wallets: {updated}")

            if missing:
                logging.warning(f"⚠ Missing accounts: {missing}")

        except Exception as e:
            logging.error(f"❌ Reconciliation error: {e}")

        time.sleep(RECONCILE_INTERVAL)


if __name__ == "__main__":
    run()
