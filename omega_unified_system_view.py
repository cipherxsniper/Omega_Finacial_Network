#!/usr/bin/env python3
import os
import sys
from datetime import datetime

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

BANK_DB = os.getenv("BANK_DB_DSN", "dbname=omega_bank host=localhost port=5432")
LEDGER_DB = os.getenv("LEDGER_DB_DSN", "dbname=omega_ledger host=localhost port=5432")


def conn(dsn):
    return psycopg2.connect(dsn)


# =========================
# BANK
# =========================
def fetch_bank():
    c = conn(BANK_DB)
    try:
        cur = c.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT a.id, a.owner_name,
                   w.id as wallet_id,
                   w.available_balance,
                   w.locked_balance,
                   w.balance_lock
            FROM accounts a
            JOIN wallets w ON w.account_id = a.id
        """)
        return cur.fetchall()
    finally:
        c.close()


# =========================
# LEDGER (FINAL CORRECT LOGIC)
# =========================
def fetch_ledger_balances():
    c = conn(LEDGER_DB)
    try:
        cur = c.cursor()

        cur.execute("""
            SELECT credit_account AS wallet, SUM(amount) AS total
            FROM ledger_entries
            GROUP BY credit_account
        """)
        credits = {r[0]: float(r[1] or 0) for r in cur.fetchall()}

        cur.execute("""
            SELECT debit_account AS wallet, SUM(amount) AS total
            FROM ledger_entries
            GROUP BY debit_account
        """)
        debits = {r[0]: float(r[1] or 0) for r in cur.fetchall()}

        # merge
        wallets = set(list(credits.keys()) + list(debits.keys()))
        balances = {}

        for w in wallets:
            balances[w] = credits.get(w, 0) - debits.get(w, 0)

        return balances

    finally:
        c.close()


# =========================
# UNIFIED VIEW
# =========================
def build():
    bank = fetch_bank()
    ledger = fetch_ledger_balances()

    accounts = []
    total_liquidity = 0

    for a in bank:
        wid = a["wallet_id"]
        bal = ledger.get(wid, 0.0)

        accounts.append({
            "owner": a["owner_name"],
            "wallet": wid,
            "bank_balance": float(a["available_balance"] or 0),
            "ledger_balance": bal,
            "locked": a["balance_lock"]
        })

        if bal > 0:
            total_liquidity += bal

    return {
        "time": datetime.utcnow().isoformat(),
        "total_liquidity": total_liquidity,
        "accounts": accounts
    }


# =========================
# DISPLAY
# =========================
def run():
    try:
        v = build()

        print("\n==============================")
        print("🏦 OMEGA UNIFIED SYSTEM VIEW")
        print("==============================\n")

        print(f"🕒 {v['time']}")
        print(f"💰 Total Liquidity: {v['total_liquidity']}\n")

        print("ACCOUNTS")
        print("-" * 80)

        for a in v["accounts"]:
            status = "LOCKED" if a["locked"] else "ACTIVE"
            print(f"{a['owner']:<25} | BANK {a['bank_balance']:<12} | LEDGER {a['ledger_balance']:<12} | {status}")

        print("-" * 80)

    except Exception as e:
        print(f"❌ ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    run()
