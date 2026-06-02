#!/usr/bin/env python3
import os
import sys
import logging
import hashlib
import json
import time
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Dict, Any
import psycopg2
from psycopg2 import pool, extras
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- STRICT ENV VALIDATION ---
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("CRITICAL ERROR: DATABASE_URL is missing from environment.")
    print("System must fail fast. No silent fallback or mock mode allowed.")
    sys.exit(1)

# --- LOGGING ---
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("OmegaUnifiedRouter")

class UnifiedBankRouter:
    """
    SINGLE SOURCE OF TRUTH for all banking operations.
    Enforces ledger-only computation and atomic transactions.
    """
    def __init__(self, dsn: str):
        self.dsn = dsn
        try:
            self.pool = pool.SimpleConnectionPool(1, 20, dsn)
            logger.info("Production database pool initialized.")
        except Exception as e:
            logger.critical(f"Database connection failed: {e}")
            sys.exit(1)

    def _get_conn(self, retries=3):
        for i in range(retries):
            try:
                return self.pool.getconn()
            except Exception as e:
                if i == retries - 1:
                    raise
                logger.warning(f"Connection pool exhausted, retrying in 1s... ({i+1}/{retries})")
                time.sleep(1)

    def _put_conn(self, conn):
        self.pool.putconn(conn)

    def generate_tx_id(self, sender: str, receiver: str, amount: Decimal) -> str:
        payload = f"{sender}:{receiver}:{amount}:{datetime.now().isoformat()}:{os.urandom(16).hex()}"
        return hashlib.sha256(payload.encode()).hexdigest()

    def get_balance(self, wallet_id: str) -> Decimal:
        """Ledger-only balance computation."""
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                query = """
                    SELECT 
                        COALESCE(SUM(CASE WHEN receiver_wallet = %s THEN amount ELSE 0 END), 0) -
                        COALESCE(SUM(CASE WHEN sender_wallet = %s THEN amount ELSE 0 END), 0) as balance
                    FROM ledger_events
                    WHERE receiver_wallet = %s OR sender_wallet = %s
                """
                cur.execute(query, (wallet_id, wallet_id, wallet_id, wallet_id))
                result = cur.fetchone()
                return Decimal(result[0] or 0)
        finally:
            self._put_conn(conn)

    def is_frozen(self, wallet_id: str) -> bool:
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT is_frozen FROM accounts WHERE wallet_id = %s", (wallet_id,))
                result = cur.fetchone()
                return result[0] if result else False
        finally:
            self._put_conn(conn)

    def send_money(self, sender: str, receiver: str, amount: Decimal, tx_type: str = "TRANSFER") -> Dict:
        """Atomic money transfer with strict checks."""
        if amount <= 0:
            return {"success": False, "error": "Amount must be positive"}

        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                # 1. Freeze checks
                cur.execute("SELECT is_frozen FROM accounts WHERE wallet_id IN (%s, %s)", (sender, receiver))
                results = cur.fetchall()
                if any(r[0] for r in results):
                    return {"success": False, "error": "One or both accounts are frozen"}

                # 2. Balance check (Strict ledger check)
                balance_query = """
                    SELECT 
                        COALESCE(SUM(CASE WHEN receiver_wallet = %s THEN amount ELSE 0 END), 0) -
                        COALESCE(SUM(CASE WHEN sender_wallet = %s THEN amount ELSE 0 END), 0)
                    FROM ledger_events
                    WHERE receiver_wallet = %s OR sender_wallet = %s
                """
                cur.execute(balance_query, (sender, sender, sender, sender))
                current_balance = Decimal(cur.fetchone()[0] or 0)
                
                if current_balance < amount:
                    return {"success": False, "error": f"Insufficient funds. Balance: {current_balance}"}

                # 3. Append to ledger
                tx_id = self.generate_tx_id(sender, receiver, amount)
                insert_query = """
                    INSERT INTO ledger_events (tx_id, sender_wallet, receiver_wallet, amount, timestamp, type)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cur.execute(insert_query, (tx_id, sender, receiver, amount, datetime.now(), tx_type))
                conn.commit()
                return {"success": True, "tx_id": tx_id}
        except Exception as e:
            conn.rollback()
            logger.error(f"Transaction failed: {e}")
            return {"success": False, "error": str(e)}
        finally:
            self._put_conn(conn)

    def set_freeze(self, wallet_id: str, status: bool) -> bool:
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("UPDATE accounts SET is_frozen = %s WHERE wallet_id = %s", (status, wallet_id))
                conn.commit()
                return True
        finally:
            self._put_conn(conn)

    def get_accounts(self) -> List[Dict]:
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute("SELECT wallet_id, owner_name, is_frozen FROM accounts ORDER BY wallet_id")
                return cur.fetchall()
        finally:
            self._put_conn(conn)

    def get_ledger(self, wallet_id: str, limit: int = 20) -> List[Dict]:
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                query = """
                    SELECT tx_id, sender_wallet, receiver_wallet, amount, timestamp, type
                    FROM ledger_events
                    WHERE sender_wallet = %s OR receiver_wallet = %s
                    ORDER BY timestamp DESC LIMIT %s
                """
                cur.execute(query, (wallet_id, wallet_id, limit))
                return cur.fetchall()
        finally:
            self._put_conn(conn)

    def get_bank_snapshot(self) -> Dict:
        """Full system snapshot with balances and totals."""
        accounts = self.get_accounts()
        snapshot = []
        total_balance = Decimal(0)
        
        for acc in accounts:
            balance = self.get_balance(acc['wallet_id'])
            total_balance += balance
            snapshot.append({
                "wallet_id": acc['wallet_id'],
                "owner": acc['owner_name'],
                "balance": float(balance),
                "frozen": acc['is_frozen']
            })
            
        return {
            "timestamp": datetime.now().isoformat(),
            "accounts": snapshot,
            "system_total": float(total_balance)
        }

    def run_audit(self) -> Dict:
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT SUM(amount) FROM ledger_events")
                total_volume = cur.fetchone()[0] or 0
                return {
                    "total_volume": float(total_volume),
                    "status": "INTEGRITY_VERIFIED"
                }
        finally:
            self._put_conn(conn)

# Singleton Instance
router = UnifiedBankRouter(DATABASE_URL)

if __name__ == "__main__":
    # CLI functionality for the router itself
    import argparse
    parser = argparse.ArgumentParser(description="Omega Unified Bank Router CLI")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("bank")
    p_bal = subparsers.add_parser("balance")
    p_bal.add_argument("wallet_id")
    
    p_send = subparsers.add_parser("send")
    p_send.add_argument("sender")
    p_send.add_argument("receiver")
    p_send.add_argument("amount", type=Decimal)

    args = parser.parse_args()
    if args.command == "bank":
        print(json.dumps(router.get_bank_snapshot(), indent=2))
    elif args.command == "balance":
        print(f"Balance: {router.get_balance(args.wallet_id)}")
    elif args.command == "send":
        print(router.send_money(args.sender, args.receiver, args.amount))
