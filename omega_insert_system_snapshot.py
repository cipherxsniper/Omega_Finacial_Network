#!/usr/bin/env python3
import os
import json
import hashlib
import psycopg2
from datetime import datetime

DATABASE_URL = os.getenv("DATABASE_URL")

def connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL missing")
    return psycopg2.connect(DATABASE_URL)

def compute_hash(data: dict) -> str:
    raw = json.dumps(data, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()

def insert_snapshot(conn, snapshot_json, ledger_hash, wallet_hash, treasury_hash, invariant_failures, active_queues):
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO system_snapshots (
            snapshot,
            snapshot_time,
            ledger_hash,
            wallet_hash,
            treasury_hash,
            invariant_failures,
            active_queues
        )
        VALUES (%s, NOW(), %s, %s, %s, %s, %s)
    """, (
        json.dumps(snapshot_json),
        ledger_hash,
        wallet_hash,
        treasury_hash,
        invariant_failures,
        active_queues
    ))

    conn.commit()

def insert_system_snapshot():
    conn = connect()

    # Example snapshot structure (replace with real Omega scan output)
    snapshot = {
        "accounts": [
            {
                "wallet_id": "omega_treasury_1",
                "owner": "treasury",
                "balance": 5600000000,
                "status": "ACTIVE"
            }
        ],
        "system": {
            "total_liquidity": 5600000000,
            "frozen_accounts": 0,
            "negative_accounts": 0
        }
    }

    ledger_hash = compute_hash(snapshot["accounts"])
    wallet_hash = compute_hash(snapshot["system"])
    treasury_hash = compute_hash(snapshot)
    invariant_failures = 0
    active_queues = 0

    insert_snapshot(
        conn,
        snapshot,
        ledger_hash,
        wallet_hash,
        treasury_hash,
        invariant_failures,
        active_queues
    )

    print("✅ snapshot inserted successfully")

if __name__ == "__main__":
    insert_system_snapshot()
