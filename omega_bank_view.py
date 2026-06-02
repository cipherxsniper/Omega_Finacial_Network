#!/usr/bin/env python3
import os
import sys
from decimal import Decimal
import psycopg2
from psycopg2 import extras

DB_URL = os.getenv("DATABASE_URL")

if not DB_URL:
    print("❌ DATABASE_URL missing")
    sys.exit(1)

def conn():
    return psycopg2.connect(DB_URL)

def get_accounts(cur):
    cur.execute("""
        SELECT wallet_id, owner_name, is_frozen
        FROM accounts
        ORDER BY owner_name ASC, wallet_id ASC
    """)
    return cur.fetchall()

def get_balance(cur, wallet_id):
    cur.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN receiver_wallet = %s THEN amount ELSE 0 END),0)
          - COALESCE(SUM(CASE WHEN sender_wallet = %s THEN amount ELSE 0 END),0)
        FROM ledger_events
        WHERE sender_wallet = %s OR receiver_wallet = %s
    """, (wallet_id, wallet_id, wallet_id, wallet_id))
    return Decimal(cur.fetchone()[0] or 0)

def get_ledger(cur, limit=10):
    cur.execute("""
        SELECT tx_id, sender_wallet, receiver_wallet, amount, timestamp
        FROM ledger_events
        ORDER BY timestamp DESC
        LIMIT %s
    """, (limit,))
    return cur.fetchall()

def run():
    c = conn()
    cur = c.cursor(cursor_factory=extras.RealDictCursor)

    print("\n==============================")
    print("   🏦 OMEGA BANK LIVE VIEW")
    print("==============================\n")

    # ACCOUNTS
    print("📁 ACCOUNTS (sorted)\n")
    accounts = get_accounts(cur)

    frozen_count = 0
    negative_count = 0
    total_liquidity = Decimal(0)

    for a in accounts:
        bal = get_balance(cur, a["wallet_id"])
        status = "❄️ FROZEN" if a["is_frozen"] else "ACTIVE"

        if a["is_frozen"]:
            frozen_count += 1
        if bal < 0:
            negative_count += 1

        total_liquidity += bal

        print(f"{a['owner_name']:<20} | {a['wallet_id']:<36} | {bal:<15} | {status}")

    # SYSTEM HEALTH
    print("\n------------------------------")
    print("⚙️ SYSTEM HEALTH")
    print("------------------------------")
    print(f"Total Liquidity   : {total_liquidity}")
    print(f"Frozen Accounts   : {frozen_count}")
    print(f"Negative Accounts : {negative_count}")

    integrity = "PASS ✅" if negative_count == 0 else "FAIL ❌"
    print(f"Ledger Integrity  : {integrity}")

    # LEDGER VIEW
    print("\n------------------------------")
    print("📒 LATEST LEDGER ENTRIES")
    print("------------------------------\n")

    ledger = get_ledger(cur, 10)
    for l in ledger:
        print(f"{l['timestamp']} | {l['tx_id'][:10]} | {l['sender_wallet']} → {l['receiver_wallet']} | {l['amount']}")

    cur.close()
    c.close()

if __name__ == "__main__":
    run()
