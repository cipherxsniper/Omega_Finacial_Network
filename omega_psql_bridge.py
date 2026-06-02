import os
import json
import psycopg2
from datetime import datetime

DB_CONFIG = {
    "dbname": os.getenv("OMEGA_DB", "omega_ledger"),
    "user": os.getenv("OMEGA_DB_USER", "postgres"),
    "password": os.getenv("OMEGA_DB_PASS", "postgres"),
    "host": os.getenv("OMEGA_DB_HOST", "localhost"),
    "port": os.getenv("OMEGA_DB_PORT", "5432"),
}

class OmegaPostgresBridge:
    def __init__(self):
        self.conn = psycopg2.connect(**DB_CONFIG)
        self.conn.autocommit = True

    def insert_account(self, account_id, name, acc_type):
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO accounts (id, name, type)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO NOTHING
            """, (account_id, name, acc_type))

    def insert_wallet(self, wallet_id, account_id, address):
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO wallets (id, account_id, address)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO NOTHING
            """, (wallet_id, account_id, address))

    def post_ledger_entry(self, entry):
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO ledger_entries (
                    id, debit_account, credit_account,
                    amount, memo, event_type, hash
                ) VALUES (%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO NOTHING
            """, (
                entry["id"],
                entry["debit"],
                entry["credit"],
                entry["amount"],
                entry.get("memo"),
                entry.get("event_type"),
                entry.get("hash"),
            ))

    def post_transaction(self, tx):
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO transactions (
                    id, wallet_id, type, amount, status, raw_event
                ) VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO NOTHING
            """, (
                tx["id"],
                tx["wallet_id"],
                tx["type"],
                tx["amount"],
                tx["status"],
                json.dumps(tx.get("raw", {}))
            ))

if __name__ == "__main__":
    bridge = OmegaPostgresBridge()

    # smoke test wiring
    bridge.insert_account("treasury_001", "Omega Treasury", "treasury")
    bridge.insert_account("merchant_001", "Merchant Pool", "merchant")

    print("[OMEGA-PSQL] Bridge online and connected.")
