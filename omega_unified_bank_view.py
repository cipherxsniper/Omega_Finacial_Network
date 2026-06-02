#!/usr/bin/env python3

import os
import sys
from decimal import Decimal
from omega_db import conn

def fetch_accounts(cur):
    cur.execute("""
        SELECT id, owner_name
        FROM accounts
        ORDER BY owner_name
    """)
    return cur.fetchall()

def fetch_wallets(cur):
    cur.execute("""
        SELECT account_id, currency, available_balance, balance_lock
        FROM wallets
        ORDER BY available_balance DESC
    """)
    return cur.fetchall()

def run():
    c = conn()
    cur = c.cursor()

    print("\n================ OMEGA BANK LIVE VIEW ================\n")

    print("ACCOUNTS:")
    accounts = fetch_accounts(cur)
    for a in accounts:
        print(a)

    print("\nWALLETS:")
    wallets = fetch_wallets(cur)
    for w in wallets:
        status = "FROZEN" if w[3] else "ACTIVE"
        print(f"{w[0]} | {w[1]} | {w[2]} | {status}")

    c.close()

if __name__ == "__main__":
    run()
