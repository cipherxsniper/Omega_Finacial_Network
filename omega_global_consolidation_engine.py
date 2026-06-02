#!/usr/bin/env python3
import os
import sys
import psycopg2
from decimal import Decimal
from datetime import datetime
from collections import defaultdict

BANK_DSN   = os.getenv("BANK_DB_DSN")
LEDGER_DSN = os.getenv("LEDGER_DB_DSN")

if not BANK_DSN or not LEDGER_DSN:
    print("❌ Missing BANK_DB_DSN or LEDGER_DB_DSN")
    sys.exit(1)


# ---------------- DB CONNECT ----------------

def connect(dsn):
    return psycopg2.connect(dsn)


# ---------------- LOAD BANK ACCOUNTS ----------------

def load_bank_accounts():
    conn = connect(BANK_DSN)
    cur = conn.cursor()

    cur.execute("""
        SELECT id, owner_name
        FROM accounts
    """)

    rows = cur.fetchall()
    conn.close()

    return [
        {"wallet": r[0], "owner": r[1]}
        for r in rows
    ]


# ---------------- LOAD LEDGER FLOWS ----------------

def load_ledger():
    conn = connect(LEDGER_DSN)
    cur = conn.cursor()

    cur.execute("""
        SELECT credit_account, debit_account, amount
        FROM ledger_entries
    """)

    rows = cur.fetchall()
    conn.close()

    return rows


# ---------------- BUILD LEDGER STATE ----------------

def compute_ledger_balance(ledger_rows):
    balance = defaultdict(Decimal)

    for credit, debit, amount in ledger_rows:
        amount = Decimal(str(amount))

        if credit:
            balance[credit] += amount
        if debit:
            balance[debit] -= amount

    return balance


# ---------------- GLOBAL CONSOLIDATION ----------------

def build_global_state():
    bank_accounts = load_bank_accounts()
    ledger_rows   = load_ledger()

    ledger_balance = compute_ledger_balance(ledger_rows)

    unified = []

    total_bank = Decimal("0")
    total_ledger = Decimal("0")

    for acc in bank_accounts:
        wid = acc["wallet"]

        bank_balance = Decimal("0")   # placeholder (extend if bank balance table exists)
        ledger_bal   = ledger_balance.get(wid, Decimal("0"))

        drift = bank_balance - ledger_bal

        total_bank += bank_balance
        total_ledger += ledger_bal

        unified.append({
            "wallet": wid,
            "owner": acc["owner"],
            "bank": float(bank_balance),
            "ledger": float(ledger_bal),
            "drift": float(drift)
        })

    genesis = next((a for a in unified if "TREASURY" in a["owner"].upper()), unified[0])

    return {
        "accounts": unified,
        "total_bank": float(total_bank),
        "total_ledger": float(total_ledger),
        "genesis_wallet": genesis
    }


# ---------------- PRINT ----------------

def run():
    state = build_global_state()

    print("\n==============================")
    print("🏦 OMEGA GLOBAL CONSOLIDATION")
    print("==============================\n")

    print(f"💰 BANK TOTAL   : {state['total_bank']}")
    print(f"📒 LEDGER TOTAL : {state['total_ledger']}\n")

    print("ACCOUNTS")
    print("-" * 90)

    for a in state["accounts"]:
        status = "OK" if abs(a["drift"]) < 0.0001 else "DRIFT"
        print(
            f"{a['owner']:<25} "
            f"BANK {a['bank']:>12.2f} | "
            f"LEDGER {a['ledger']:>12.2f} | "
            f"DRIFT {a['drift']:>12.2f} | "
            f"{status}"
        )

    print("-" * 90)

    g = state["genesis_wallet"]
    print("\n🔱 GENESIS WALLET")
    print(f"Owner : {g['owner']}")
    print(f"Wallet: {g['wallet']}\n")


if __name__ == "__main__":
    run()
