#!/usr/bin/env python3
import os
import sys
import logging
import argparse
import hashlib
import json
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Dict, Any
import psycopg2
from psycopg2 import pool, extras
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
DB_URL = os.getenv("DATABASE_URL")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# Setup Logging
logging.basicConfig(
    level=LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("omega_bank_cli.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("OmegaBankCLI")

class DatabaseWrapper:
    def __init__(self, dsn: str):
        try:
            self.pool = pool.SimpleConnectionPool(1, 10, dsn)
            logger.info("Database connection pool initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize database pool: {e}")
            sys.exit(1)

    def get_connection(self):
        return self.pool.getconn()

    def put_connection(self, conn):
        self.pool.putconn(conn)

    def execute_query(self, query: str, params: tuple = None, fetch: bool = False):
        conn = self.get_connection()
        try:
            with conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute(query, params)
                if fetch:
                    return cur.fetchall()
                conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Query execution failed: {e}")
            raise
        finally:
            self.put_connection(conn)

    def execute_transaction(self, queries: List[tuple]):
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                for query, params in queries:
                    cur.execute(query, params)
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Transaction failed: {e}")
            raise
        finally:
            self.put_connection(conn)

db = DatabaseWrapper(DB_URL) if DB_URL else None

def check_db():
    if not db:
        print("Error: DATABASE_URL not set in .env file.")
        sys.exit(1)

def generate_tx_id(sender: str, receiver: str, amount: Decimal, timestamp: datetime) -> str:
    payload = f"{sender}:{receiver}:{amount}:{timestamp.isoformat()}:{os.urandom(8).hex()}"
    return hashlib.sha256(payload.encode()).hexdigest()

def get_balance(account_id: str) -> Decimal:
    check_db()
    # Ledger-only balance computation
    query = """
        SELECT 
            COALESCE(SUM(CASE WHEN receiver_id = %s THEN amount ELSE 0 END), 0) -
            COALESCE(SUM(CASE WHEN sender_id = %s THEN amount ELSE 0 END), 0) as balance
        FROM ledger
        WHERE receiver_id = %s OR sender_id = %s
    """
    result = db.execute_query(query, (account_id, account_id, account_id, account_id), fetch=True)
    return Decimal(result[0]['balance']) if result else Decimal(0)

def is_frozen(account_id: str) -> bool:
    check_db()
    query = "SELECT is_frozen FROM accounts WHERE account_id = %s"
    result = db.execute_query(query, (account_id,), fetch=True)
    return result[0]['is_frozen'] if result else False

def cmd_balance(args):
    balance = get_balance(args.account_id)
    frozen = " [FROZEN]" if is_frozen(args.account_id) else ""
    print(f"Account: {args.account_id}")
    print(f"Balance: {balance}{frozen}")

def cmd_ledger(args):
    check_db()
    query = """
        SELECT tx_id, sender_id, receiver_id, amount, timestamp, description 
        FROM ledger 
        WHERE sender_id = %s OR receiver_id = %s 
        ORDER BY timestamp DESC LIMIT %s
    """
    results = db.execute_query(query, (args.account_id, args.account_id, args.limit), fetch=True)
    print(f"Ledger for {args.account_id}:")
    for row in results:
        print(f"{row['timestamp']} | {row['tx_id'][:8]} | {row['sender_id']} -> {row['receiver_id']} | {row['amount']} | {row['description']}")

def cmd_send(args):
    check_db()
    if is_frozen(args.sender_id):
        print(f"Error: Sender account {args.sender_id} is frozen.")
        return
    
    current_balance = get_balance(args.sender_id)
    if current_balance < args.amount:
        print(f"Error: Insufficient funds. Current balance: {current_balance}")
        return

    tx_id = generate_tx_id(args.sender_id, args.receiver_id, args.amount, datetime.now())
    
    queries = [
        ("INSERT INTO ledger (tx_id, sender_id, receiver_id, amount, timestamp, description) VALUES (%s, %s, %s, %s, %s, %s)",
         (tx_id, args.sender_id, args.receiver_id, args.amount, datetime.now(), args.description))
    ]
    
    try:
        db.execute_transaction(queries)
        print(f"Transfer successful. TX_ID: {tx_id}")
    except Exception as e:
        print(f"Transfer failed: {e}")

def cmd_freeze(args):
    check_db()
    db.execute_query("UPDATE accounts SET is_frozen = TRUE WHERE account_id = %s", (args.account_id,))
    print(f"Account {args.account_id} frozen.")

def cmd_unfreeze(args):
    check_db()
    db.execute_query("UPDATE accounts SET is_frozen = FALSE WHERE account_id = %s", (args.account_id,))
    print(f"Account {args.account_id} unfrozen.")

def cmd_accounts(args):
    check_db()
    results = db.execute_query("SELECT account_id, owner_name, is_frozen FROM accounts", fetch=True)
    print("System Accounts:")
    for row in results:
        status = "FROZEN" if row['is_frozen'] else "ACTIVE"
        print(f"{row['account_id']} | {row['owner_name']} | {status}")

def cmd_audit(args):
    check_db()
    # Cross-check sum of all balances (should be zero in double-entry, or match total supply)
    query = "SELECT SUM(amount) FROM ledger"
    result = db.execute_query(query, fetch=True)
    total_volume = result[0]['sum'] if result[0]['sum'] else 0
    print(f"Audit Report - {datetime.now()}")
    print(f"Total Transaction Volume: {total_volume}")
    
    # Check for negative balances (if not allowed)
    query = """
        WITH balances AS (
            SELECT account_id, 
                   COALESCE(SUM(CASE WHEN receiver_id = account_id THEN amount ELSE 0 END), 0) -
                   COALESCE(SUM(CASE WHEN sender_id = account_id THEN amount ELSE 0 END), 0) as balance
            FROM accounts, ledger
            GROUP BY account_id
        )
        SELECT * FROM balances WHERE balance < 0
    """
    neg_balances = db.execute_query(query, fetch=True)
    if neg_balances:
        print("WARNING: Negative balances detected!")
        for row in neg_balances:
            print(f"Account: {row['account_id']} | Balance: {row['balance']}")
    else:
        print("Integrity Check: All accounts within limits.")

def cmd_snapshot(args):
    check_db()
    accounts = db.execute_query("SELECT * FROM accounts", fetch=True)
    ledger = db.execute_query("SELECT * FROM ledger", fetch=True)
    
    snapshot = {
        "timestamp": datetime.now().isoformat(),
        "accounts": accounts,
        "ledger": ledger
    }
    
    filename = f"omega_snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, 'w') as f:
        json.dump(snapshot, f, default=str, indent=2)
    print(f"Snapshot saved to {filename}")

def main():
    parser = argparse.ArgumentParser(description="Omega Bank Production CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Balance
    p_balance = subparsers.add_parser("balance")
    p_balance.add_argument("account_id")
    p_balance.set_defaults(func=cmd_balance)

    # Ledger
    p_ledger = subparsers.add_parser("ledger")
    p_ledger.add_argument("account_id")
    p_ledger.add_argument("--limit", type=int, default=10)
    p_ledger.set_defaults(func=cmd_ledger)

    # Send
    p_send = subparsers.add_parser("send")
    p_send.add_argument("sender_id")
    p_send.add_argument("receiver_id")
    p_send.add_argument("amount", type=Decimal)
    p_send.add_argument("--description", default="Transfer")
    p_send.set_defaults(func=cmd_send)

    # Freeze/Unfreeze
    p_freeze = subparsers.add_parser("freeze")
    p_freeze.add_argument("account_id")
    p_freeze.set_defaults(func=cmd_freeze)

    p_unfreeze = subparsers.add_parser("unfreeze")
    p_unfreeze.add_argument("account_id")
    p_unfreeze.set_defaults(func=cmd_unfreeze)

    # Accounts
    p_accounts = subparsers.add_parser("accounts")
    p_accounts.set_defaults(func=cmd_accounts)

    # Audit
    p_audit = subparsers.add_parser("audit")
    p_audit.set_defaults(func=cmd_audit)

    # Snapshot
    p_snapshot = subparsers.add_parser("snapshot")
    p_snapshot.set_defaults(func=cmd_snapshot)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
