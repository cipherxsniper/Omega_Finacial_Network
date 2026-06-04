#!/usr/bin/env python3

import uuid
import hashlib
import psycopg2
import os
from datetime import datetime

DB_CONFIG = {
    "dbname": os.getenv("OMEGA_DB", "omega_bank"),
    "user": os.getenv("OMEGA_USER", "postgres"),
    "password": os.getenv("OMEGA_PASSWORD", ""),
    "host": os.getenv("OMEGA_HOST", "localhost"),
    "port": os.getenv("OMEGA_PORT", "5432"),
}

def conn():
    return psycopg2.connect(**DB_CONFIG)

def generate_hash(payload: str) -> str:
    return hashlib.md5(payload.encode()).hexdigest()

def get_wallet(conn, account_id):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id
            FROM wallets
            WHERE account_id = %s
        """, (account_id,))
        row = cur.fetchone()
        if not row:
            raise Exception(f"Wallet not found for account {account_id}")
        return row[0]

def transfer(from_account, to_account, amount, memo="TRANSFER"):
    tx_id = str(uuid.uuid4())

    with conn() as connection:
        with connection.cursor() as cur:

            from_wallet = get_wallet(connection, from_account)
            to_wallet = get_wallet(connection, to_account)

            # DEBIT ENTRY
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
                    %s, %s, %s,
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
                memo,
                generate_hash(tx_id + from_account)
            ))

            # CREDIT ENTRY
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
                    %s, %s, %s,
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
                memo,
                generate_hash(tx_id + to_account)
            ))

            connection.commit()

    print(f"✅ TX COMPLETE")
    print(f"TX_ID: {tx_id}")
    print(f"FROM: {from_account}")
    print(f"TO: {to_account}")
    print(f"AMOUNT: {amount}")

if __name__ == "__main__":
    import sys

    if len(sys.argv) != 4:
        print("Usage: python omega_transaction_router.py FROM_ACCOUNT TO_ACCOUNT AMOUNT")
        exit(1)

    transfer(sys.argv[1], sys.argv[2], float(sys.argv[3]))
