#!/usr/bin/env python3
import os
import sys
import logging
import hashlib
import json
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Dict, Any
import psycopg2
from psycopg2 import pool, extras
from omega_env_guard import validate_env, get_db_url

# Ensure environment is valid
validate_env()

# Setup Logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("OmegaMoneyRouter")

class MoneyRouter:
    """
    SINGLE SOURCE OF TRUTH for all financial operations.
    Enforces ledger-only writes, atomicity, and freeze checks.
    """
    def __init__(self):
        dsn = get_db_url()
        try:
            self.pool = pool.SimpleConnectionPool(1, 20, dsn)
            logger.info("Production database pool initialized.")
        except Exception as e:
            logger.critical(f"Database connection failed: {e}")
            sys.exit(1)

    def _get_conn(self):
        return self.pool.getconn()

    def _put_conn(self, conn):
        self.pool.putconn(conn)

    def generate_tx_id(self, sender: str, receiver: str, amount: Decimal) -> str:
        payload = f"{sender}:{receiver}:{amount}:{datetime.now().isoformat()}:{os.urandom(16).hex()}"
        return hashlib.sha256(payload.encode()).hexdigest()

    def get_balance(self, wallet_id: str) -> Decimal:
        """
        STRICT: Ledger-only balance computation.
        """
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
                return Decimal(result[0]) if result else Decimal(0)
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

    def list_accounts(self) -> List[Dict]:
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute("SELECT wallet_id, owner_name, is_frozen FROM accounts")
                return cur.fetchall()
        finally:
            self._put_conn(conn)

    def get_ledger(self, wallet_id: str, limit: int = 10) -> List[Dict]:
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

    def send_money(self, sender: str, receiver: str, amount: Decimal, tx_type: str = "TRANSFER") -> Dict:
        """
        ATOMIC TRANSFER:
        1. Check freeze status
        2. Check sufficient funds
        3. Insert into ledger_events (APPEND-ONLY)
        """
        if amount <= 0:
            return {"success": False, "error": "Amount must be positive"}

        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                # 1. Freeze Check
                cur.execute("SELECT is_frozen FROM accounts WHERE wallet_id = %s", (sender,))
                s_frozen = cur.fetchone()
                if s_frozen and s_frozen[0]:
                    return {"success": False, "error": f"Sender {sender} is frozen"}

                cur.execute("SELECT is_frozen FROM accounts WHERE wallet_id = %s", (receiver,))
                r_frozen = cur.fetchone()
                if r_frozen and r_frozen[0]:
                    return {"success": False, "error": f"Receiver {receiver} is frozen"}

                # 2. Balance Check (Strict Ledger Check)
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

                # 3. Execute Transfer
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

    def set_freeze_status(self, wallet_id: str, status: bool) -> bool:
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("UPDATE accounts SET is_frozen = %s WHERE wallet_id = %s", (status, wallet_id))
                conn.commit()
                return True
        except Exception as e:
            conn.rollback()
            logger.error(f"Freeze status update failed: {e}")
            return False
        finally:
            self._put_conn(conn)

    def run_audit(self) -> Dict:
        """
        Integrity check: sum of all ledger events must be balanced (if double-entry)
        or check for negative balances in accounts.
        """
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute("SELECT SUM(amount) as total_volume FROM ledger_events")
                total_volume = cur.fetchone()['total_volume'] or 0
                
                # Check for accounts with negative balances
                negative_check = """
                    WITH balances AS (
                        SELECT wallet_id, 
                               COALESCE(SUM(CASE WHEN receiver_wallet = wallet_id THEN amount ELSE 0 END), 0) -
                               COALESCE(SUM(CASE WHEN sender_wallet = wallet_id THEN amount ELSE 0 END), 0) as balance
                        FROM accounts, ledger_events
                        GROUP BY wallet_id
                    )
                    SELECT * FROM balances WHERE balance < 0
                """
                cur.execute(negative_check)
                violations = cur.fetchall()
                
                return {
                    "timestamp": datetime.now().isoformat(),
                    "total_volume": float(total_volume),
                    "integrity": len(violations) == 0,
                    "violations": violations
                }
        finally:
            self._put_conn(conn)

# Singleton instance
router = MoneyRouter()
