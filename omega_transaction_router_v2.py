#!/usr/bin/env python3

import uuid
import hashlib
import psycopg2
import os
import sys

DB_CONFIG = {
    "dbname": "omega_bank",
    "user": "postgres",
    "password": "",
    "host": "localhost",
    "port": "5432",
}

def conn():
    return psycopg2.connect(**DB_CONFIG)

def resolve_wallet(cur, account_id):
    cur.execute("""
        SELECT id
        FROM wallets
        WHERE account_id = %s
    """, (account_id,))
    row = cur.fetchone()

    if not row:
        raise Exception(f"Wallet NOT FOUND for account_id={account_id}")

    return row[0]

def hash_tx(tx):
    return hashlib.md5(tx.encode()).hexdigest()

def transfer(from_account, to_account, amount):

    tx_id = str(uuid.uuid4())

    with conn() as c:
        with c.cursor() as cur:

            from_wallet = resolve_wallet(cur, from_account)
            to_wallet = resolve_wallet(cur, to_account)

            # DEBIT
            cur.execute("""
                INSERT INTO ledger_entries (
                    id,
                    transaction_id,
                    wallet_id,
                    direction,
                    amount,
                    debit_account,
                    credit_account,
                    memo,
                    event_type,
                    hash,
                    created_at
                )
                VALUES (
                    %s,%s,%s,
                    'DEBIT',
                    %s,
                    %s,
                    %s,
                    %s,
                    'TRANSFER',
                    %s,
                    NOW()
                )
            """, (
                str(uuid.uuid4()),
                tx_id,
                from_wallet,
                amount,
                from_account,
                to_account,
                "TRANSFER",
                hash_tx(tx_id + "debit")
            ))

            # CREDIT
            cur.execute("""
                INSERT INTO ledger_entries (
                    id,
                    transaction_id,
                    wallet_id,
                    direction,
                    amount,
                    debit_account,
                    credit_account,
                    memo,
                    event_type,
                    hash,
                    created_at
                )
                VALUES (
                    %s,%s,%s,
                    'CREDIT',
                    %s,
                    %s,
                    %s,
                    %s,
                    'TRANSFER',
                    %s,
                    NOW()
                )
            """, (
                str(uuid.uuid4()),
                tx_id,
                to_wallet,
                amount,
                from_account,
                to_account,
                "TRANSFER",
                hash_tx(tx_id + "credit")
            ))

            c.commit()

    print("✅ TRANSFER COMPLETE")
    print("TX:", tx_id)

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("usage: from_account to_account amount")
        sys.exit(1)

    transfer(sys.argv[1], sys.argv[2], float(sys.argv[3]))
