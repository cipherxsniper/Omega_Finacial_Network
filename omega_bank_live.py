#!/usr/bin/env python3

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from decimal import Decimal

BANK_DSN = os.getenv("BANK_DB_DSN", "dbname=omega_bank host=localhost port=5432")
LEDGER_DSN = os.getenv("LEDGER_DB_DSN", "dbname=omega_ledger host=localhost port=5432")


# =========================
# CONNECTIONS
# =========================
def bank_conn():
    return psycopg2.connect(BANK_DSN)

def ledger_conn():
    return psycopg2.connect(LEDGER_DSN)


# =========================
# BANK ACCOUNTS + WALLETS
# =========================
def get_bank_accounts():
    conn = bank_conn()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT
                a.id as account_id,
                a.owner_name,
                w.id as wallet_id,
                w.available_balance,
                w.locked_balance,
                w.balance_lock
            FROM accounts a
            JOIN wallets w ON w.account_id = a.id
        """)
        return cur.fetchall()
    finally:
        conn.close()


# =========================
# LEDGER BALANCES (REAL MAPPING FIX)
# =========================
def get_ledger_balances():
    conn = ledger_conn()
    try:
        cur = conn.cursor()

        # CREDIT SIDE
        cur.execute("""
            SELECT credit_account, SUM(amount)
            FROM ledger_entries
            GROUP BY credit_account
        """)
        credits = {r[0]: float(r[1] or 0) for r in cur.fetchall()}

        # DEBIT SIDE
        cur.execute("""
            SELECT debit_account, SUM(amount)
            FROM ledger_entries
            GROUP BY debit_account
        """)
        debits = {r[0]: float(r[1] or 0) for r in cur.fetchall()}

        wallets = set(list(credits.keys()) + list(debits.keys()))

        balances = {}
        for w in wallets:
            balances[w] = credits.get(w, 0) - debits.get(w, 0)

        return balances
    finally:
        conn.close()


# =========================
# LIVE BANK VIEW
# =========================
def run():
    accounts = get_bank_accounts()
    ledger = get_ledger_balances()

    print("\n==============================")
    print("🏦 OMEGA BANK LIVE SYSTEM")
    print("==============================\n")

    total_liquidity = 0

    for a in accounts:
        wallet = a["wallet_id"]

        ledger_balance = ledger.get(wallet, 0)
        bank_balance = float(a["available_balance"] or 0)

        total_liquidity += max(ledger_balance, 0)

        status = "LOCKED" if a["balance_lock"] else "ACTIVE"

        print(
            f"{a['owner_name']:<25} | "
            f"WALLET {wallet[:8]}... | "
            f"BANK {bank_balance:>12,.2f} | "
            f"LEDGER {ledger_balance:>12,.2f} | "
            f"{status}"
        )

    print("\n--------------------------------")
    print(f"💰 TOTAL SPENDABLE LIQUIDITY: {total_liquidity:,.2f}")
    print("--------------------------------\n")


if __name__ == "__main__":
    run()
