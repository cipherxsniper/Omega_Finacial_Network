#!/usr/bin/env python3

import os
import sys
import json
import hashlib
from decimal import Decimal
from datetime import datetime
from collections import defaultdict

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

# =========================================================
# CONFIG
# =========================================================
BANK_DSN   = os.getenv("BANK_DB_DSN", "dbname=omega_bank host=localhost port=5432")
LEDGER_DSN = os.getenv("LEDGER_DB_DSN", "dbname=omega_ledger host=localhost port=5432")


# =========================================================
# CONNECTIONS
# =========================================================
def bank():
    return psycopg2.connect(BANK_DSN)

def ledger():
    return psycopg2.connect(LEDGER_DSN)


# =========================================================
# LEDGER ENGINE (CORRECT SCHEMA)
# credit_account / debit_account
# =========================================================
def load_ledger_balances():
    conn = ledger()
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

    conn.close()

    wallets = set(list(credits.keys()) + list(debits.keys()))

    balances = {}
    for w in wallets:
        balances[w] = credits.get(w, 0) - debits.get(w, 0)

    return balances


# =========================================================
# BANK DATA
# =========================================================
def load_bank_accounts():
    conn = bank()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT
            a.id,
            a.owner_name,
            a.created_at,
            w.id as wallet_id,
            w.available_balance,
            w.locked_balance,
            w.balance_lock
        FROM accounts a
        JOIN wallets w ON w.account_id = a.id
    """)

    rows = cur.fetchall()
    conn.close()
    return rows


# =========================================================
# FRAUD / ANOMALY DETECTION
# =========================================================
def detect_anomalies(accounts, ledger_map):
    anomalies = []

    for acc in accounts:
        wid = acc["wallet_id"]
        bank_balance = float(acc["available_balance"] or 0)
        ledger_balance = float(ledger_map.get(wid, 0))

        drift = abs(bank_balance - ledger_balance)

        if drift > 0.01:
            anomalies.append({
                "wallet": wid,
                "bank": bank_balance,
                "ledger": ledger_balance,
                "drift": drift
            })

    return anomalies


# =========================================================
# LIQUIDITY ENGINE
# =========================================================
def compute_liquidity(accounts, ledger_map):
    total = 0
    reserved = 0

    for acc in accounts:
        wid = acc["wallet_id"]
        bal = float(ledger_map.get(wid, 0))

        if bal > 0:
            total += bal
        else:
            reserved += abs(bal)

    return {
        "spendable": total,
        "reserved": reserved,
        "net": total - reserved
    }


# =========================================================
# TREASURY PROTECTION (GENESIS LOCK)
# =========================================================
def identify_treasury(accounts):
    treasury = []

    for acc in accounts:
        name = (acc["owner_name"] or "").lower()
        if "treasury" in name or "system" in name:
            treasury.append(acc)

    return treasury


# =========================================================
# CORE SNAPSHOT ENGINE
# =========================================================
def build_snapshot():
    accounts = load_bank_accounts()
    ledger_map = load_ledger_balances()

    anomalies = detect_anomalies(accounts, ledger_map)
    liquidity = compute_liquidity(accounts, ledger_map)
    treasury = identify_treasury(accounts)

    snapshot = {
        "timestamp": datetime.utcnow().isoformat(),
        "accounts": len(accounts),
        "wallets": len(ledger_map),
        "liquidity": liquidity,
        "treasury_accounts": len(treasury),
        "anomalies": anomalies,
        "system_health": "OK" if len(anomalies) == 0 else "DEGRADED"
    }

    return snapshot, accounts, ledger_map


# =========================================================
# CLI VIEW
# =========================================================
def run():
    snapshot, accounts, ledger_map = build_snapshot()

    print("\n==============================")
    print("🏦 OMEGA BANK CORE LAYER")
    print("==============================\n")

    print(f"🕒 {snapshot['timestamp']}")
    print(f"💰 Spendable Liquidity: {snapshot['liquidity']['spendable']:,.2f}")
    print(f"🔒 Reserved Liquidity : {snapshot['liquidity']['reserved']:,.2f}")
    print(f"⚖️  System Health      : {snapshot['system_health']}")
    print()

    print("ACCOUNTS")
    print("-" * 80)

    for acc in accounts:
        wid = acc["wallet_id"]
        ledger_bal = ledger_map.get(wid, 0)

        status = "LOCKED" if acc["balance_lock"] else "ACTIVE"

        print(
            f"{acc['owner_name']:<25} | "
            f"BANK {float(acc['available_balance'] or 0):>12,.2f} | "
            f"LEDGER {ledger_bal:>12,.2f} | "
            f"{status}"
        )

    print("-" * 80)

    if snapshot["anomalies"]:
        print("\n⚠️ ANOMALIES DETECTED")
        for a in snapshot["anomalies"]:
            print(f" - {a['wallet']} drift={a['drift']:.2f}")


# =========================================================
# ENTRY
# =========================================================
if __name__ == "__main__":
    run()
