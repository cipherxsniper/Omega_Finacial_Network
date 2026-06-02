#!/usr/bin/env python3

import os
import psycopg2
from decimal import Decimal
from datetime import datetime

BANK_DSN = os.getenv("BANK_DB_DSN", "dbname=omega_bank host=localhost port=5432")
LEDGER_DSN = os.getenv("LEDGER_DB_DSN", "dbname=omega_ledger host=localhost port=5432")


def get_bank_wallets():
    conn = psycopg2.connect(BANK_DSN)
    cur = conn.cursor()

    cur.execute("""
        SELECT w.id, w.account_id, w.available_balance
        FROM wallets w
    """)

    data = cur.fetchall()
    conn.close()
    return data


def get_accounts():
    conn = psycopg2.connect(BANK_DSN)
    cur = conn.cursor()

    cur.execute("""
        SELECT id, owner_name
        FROM accounts
    """)

    data = cur.fetchall()
    conn.close()
    return data


def insert_genesis_entries():
    wallets = get_bank_wallets()

    conn = psycopg2.connect(LEDGER_DSN)
    cur = conn.cursor()

    print("\n🔥 BUILDING GENESIS LEDGER STATE...\n")

    for wallet_id, account_id, balance in wallets:

        balance = Decimal(str(balance or 0))

        if balance == 0:
            continue

        # Convert BANK → LEDGER as GENESIS CREDIT ENTRY
        cur.execute("""
            INSERT INTO ledger_entries (
                id,
                credit_account,
                debit_account,
                amount,
                memo,
                event_type,
                hash,
                created_at
            )
            VALUES (
                gen_random_uuid()::text,
                %s,
                'GENESIS',
                %s,
                'GENESIS BOOTSTRAP FROM BANK STATE',
                'GENESIS',
                md5(random()::text),
                NOW()
            )
        """, (wallet_id, float(balance)))

    conn.commit()
    conn.close()

    print("✅ GENESIS LEDGER SYNC COMPLETE")


if __name__ == "__main__":
    insert_genesis_entries()
