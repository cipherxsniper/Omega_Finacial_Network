#!/usr/bin/env python3

import os
import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from decimal import Decimal
from collections import defaultdict
from datetime import datetime

BANK_DSN = os.getenv("BANK_DB_DSN")
LEDGER_DSN = os.getenv("LEDGER_DB_DSN")

GENESIS_OWNER = "OMEGA_SYSTEM_TREASURY"

def db(dsn):
    if not dsn:
        print("❌ Missing DSN")
        sys.exit(1)
    return psycopg2.connect(dsn)

# -------------------------
# BANK ACCOUNTS
# -------------------------
def fetch_bank_accounts():
    conn = db(BANK_DSN)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT id, owner_name
        FROM accounts
    """)

    rows = cur.fetchall()
    conn.close()
    return rows

# -------------------------
# LEDGER NORMALIZATION
# -------------------------
def fetch_ledger():
    conn = db(LEDGER_DSN)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT credit_account, debit_account, amount
        FROM ledger_entries
    """)

    rows = cur.fetchall()
    conn.close()
    return rows

# -------------------------
# BUILD BALANCES
# -------------------------
def build_balances(ledger_rows):
    balances = defaultdict(Decimal)

    for r in ledger_rows:
        credit = r["credit_account"]
        debit = r["debit_account"]
        amt = Decimal(str(r["amount"]))

        if credit:
            balances[credit] += amt
        if debit:
            balances[debit] -= amt

    return balances

# -------------------------
# UNIFIED VIEW
# -------------------------
def run():
    print("\n==============================")
    print("🏦 OMEGA UNIFIED FINANCIAL CORE")
    print("==============================\n")

    accounts = fetch_bank_accounts()
    ledger = fetch_ledger()
    balances = build_balances(ledger)

    total = sum(balances.values())

    print(f"💰 TOTAL LEDGER LIQUIDITY: {total}\n")

    print("ACCOUNTS")
    print("-" * 80)

    genesis = None

    for a in accounts:
        acc_id = a["id"]
        owner = a["owner_name"]

        bal = balances.get(owner, Decimal("0"))

        if owner == GENESIS_OWNER:
            genesis = (owner, bal)

        print(f"{owner:<25} | LEDGER {bal:>12} | ID {acc_id}")

    print("-" * 80)

    print("\n🔱 GENESIS WALLET")
    if genesis:
        print(f"Owner: {genesis[0]}")
        print(f"Ledger Balance: {genesis[1]}")
    else:
        print("⚠️ Genesis wallet not found in ledger mapping")

    print("\n==============================")
    print("END CORE RECONCILIATION")
    print("==============================\n")

if __name__ == "__main__":
    run()
