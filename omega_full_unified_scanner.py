#!/usr/bin/env python3

import os
import psycopg2
import json
from decimal import Decimal
from collections import defaultdict
from pathlib import Path
from datetime import datetime

BANK_DSN   = os.getenv("BANK_DB_DSN", "dbname=omega_bank host=localhost port=5432")
LEDGER_DSN = os.getenv("LEDGER_DB_DSN", "dbname=omega_ledger host=localhost port=5432")

BASE_DIR = Path.cwd()

# ---------------- CONNECT ----------------

def db(dsn):
    return psycopg2.connect(dsn)

# ---------------- SCAN FILE SYSTEM ----------------

def scan_files():
    snapshots = []

    for f in BASE_DIR.rglob("*.json"):
        try:
            data = json.loads(f.read_text())
            snapshots.append(data)
        except:
            continue

    return snapshots

# ---------------- BANK SCAN ----------------

def scan_bank():
    conn = db(BANK_DSN)
    cur = conn.cursor()

    cur.execute("""
        SELECT id, owner_name
        FROM accounts
    """)

    rows = cur.fetchall()
    conn.close()

    return rows

# ---------------- LEDGER SCAN ----------------

def scan_ledger():
    conn = db(LEDGER_DSN)
    cur = conn.cursor()

    cur.execute("""
        SELECT credit_account, debit_account, amount
        FROM ledger_entries
    """)

    rows = cur.fetchall()
    conn.close()

    return rows

# ---------------- BUILD BALANCES ----------------

def build_ledger_balance(rows):
    bal = defaultdict(Decimal)

    for c, d, amt in rows:
        amt = Decimal(str(amt))
        if c:
            bal[c] += amt
        if d:
            bal[d] -= amt

    return bal

# ---------------- FORMAT USD ----------------

def usd(v):
    return f"${float(v):,.2f}"

# ---------------- MAIN ENGINE ----------------

def run():
    print("\n==============================")
    print("🏦 OMEGA FULL SYSTEM SCANNER")
    print("==============================\n")

    bank_accounts = scan_bank()
    ledger_rows   = scan_ledger()
    files         = scan_files()

    ledger_bal = build_ledger_balance(ledger_rows)

    total = Decimal("0")

    print("ACCOUNTS (BANK + LEDGER MERGED)")
    print("-" * 90)

    for acc_id, owner in bank_accounts:
        lb = ledger_bal.get(acc_id, Decimal("0"))

        total += lb

        print(
            f"{owner:<25} | "
            f"LEDGER {usd(lb):>12} | "
            f"ACCOUNT {acc_id}"
        )

    print("-" * 90)

    print(f"\n💰 TOTAL LEDGER LIQUIDITY: {usd(total)}\n")

    # ---------------- FILE SNAPSHOT LAYER ----------------

    if files:
        print("📦 FILE SYSTEM SNAPSHOTS FOUND")
        print("-" * 90)
        for f in files[:10]:
            print(f)

    print("\n🔱 GENESIS CHECK")
    genesis = next((a for a in bank_accounts if "TREASURY" in a[1].upper()), None)

    if genesis:
        print(f"Genesis Owner : {genesis[1]}")
        print(f"Genesis Wallet : {genesis[0]}")

    print("\n==============================")
    print("END FULL SCAN")
    print("==============================\n")


if __name__ == "__main__":
    run()
