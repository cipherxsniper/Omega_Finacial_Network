#!/usr/bin/env python3
"""
OMEGA MONEY ROUTER (PRODUCTION CORE)
Deterministic ledger-based transfer engine with:
- atomic Postgres transactions
- row-level locking
- idempotency protection
- freeze enforcement
- event emission hooks
"""

import os
import hashlib
import logging
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import sql

# ----------------------------
# CONFIG
# ----------------------------

DB_URL = os.getenv("DATABASE_URL")

logging.basicConfig(
    level="INFO",
    format="%(asctime)s | %(levelname)s | %(message)s"
)

log = logging.getLogger("OMEGA_ROUTER")


# ----------------------------
# CORE ROUTER
# ----------------------------

class OmegaMoneyRouter:
    def __init__(self, dsn: str):
        if not dsn:
            raise RuntimeError("DATABASE_URL missing")

        self.dsn = dsn

    # ----------------------------
    # CONNECTION
    # ----------------------------

    def _conn(self):
        return psycopg2.connect(self.dsn)

    # ----------------------------
    # ID GENERATION (DETERMINISTIC TX)
    # ----------------------------

    def _tx_id(self, sender: str, receiver: str, amount: Decimal, nonce: str) -> str:
        raw = f"{sender}:{receiver}:{amount}:{nonce}"
        return hashlib.sha256(raw.encode()).hexdigest()

    # ----------------------------
    # ACCOUNT LOCKING
    # ----------------------------

    def _lock_accounts(self, cur, sender: str, receiver: str):
        cur.execute("""
            SELECT account_id, is_frozen
            FROM accounts
            WHERE account_id IN (%s, %s)
            FOR UPDATE
        """, (sender, receiver))

        rows = cur.fetchall()
        if len(rows) != 2:
            raise Exception("INVALID_ACCOUNTS")

        for r in rows:
            if r["is_frozen"]:
                raise Exception(f"ACCOUNT_FROZEN:{r['account_id']}")

    # ----------------------------
    # BALANCE CALCULATION (LEDGER SOURCE OF TRUTH)
    # ----------------------------

    def _balance(self, cur, account_id: str) -> Decimal:
        cur.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN receiver_id = %s THEN amount ELSE 0 END), 0)
                - COALESCE(SUM(CASE WHEN sender_id = %s THEN amount ELSE 0 END), 0)
                AS balance
            FROM ledger
            WHERE sender_id = %s OR receiver_id = %s
        """, (account_id, account_id, account_id, account_id))

        row = cur.fetchone()
        return Decimal(row["balance"] or 0)

    # ----------------------------
    # IDEMPOTENCY CHECK
    # ----------------------------

    def _exists_tx(self, cur, tx_id: str) -> bool:
        cur.execute("SELECT 1 FROM ledger WHERE tx_id = %s LIMIT 1", (tx_id,))
        return cur.fetchone() is not None

    # ----------------------------
    # MAIN TRANSFER ROUTE
    # ----------------------------

    def transfer(self, sender: str, receiver: str, amount: Decimal, nonce: str = None) -> Dict[str, Any]:
        nonce = nonce or datetime.utcnow().isoformat()
        tx_id = self._tx_id(sender, receiver, amount, nonce)

        conn = self._conn()
        try:
            conn.autocommit = False
            cur = conn.cursor(cursor_factory=RealDictCursor)

            # LOCK ACCOUNTS
            self._lock_accounts(cur, sender, receiver)

            # IDEMPOTENCY CHECK
            if self._exists_tx(cur, tx_id):
                conn.rollback()
                return {"status": "DUPLICATE", "tx_id": tx_id}

            # BALANCE CHECK
            sender_balance = self._balance(cur, sender)
            if sender_balance < amount:
                conn.rollback()
                raise Exception(f"INSUFFICIENT_FUNDS:{sender_balance}")

            now = datetime.utcnow()

            # ----------------------------
            # LEDGER WRITE (DOUBLE ENTRY)
            # ----------------------------

            cur.execute("""
                INSERT INTO ledger (
                    tx_id, sender_id, receiver_id, amount, timestamp, description
                ) VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                tx_id,
                sender,
                receiver,
                amount,
                now,
                "OMEGA_ROUTER_TRANSFER"
            ))

            conn.commit()

            # EVENT EMISSION HOOK
            self._emit_event({
                "type": "TRANSFER",
                "tx_id": tx_id,
                "sender": sender,
                "receiver": receiver,
                "amount": str(amount),
                "timestamp": now.isoformat()
            })

            return {
                "status": "SUCCESS",
                "tx_id": tx_id,
                "sender": sender,
                "receiver": receiver,
                "amount": str(amount)
            }

        except Exception as e:
            conn.rollback()
            log.error(f"TRANSFER_FAILED: {e}")
            return {"status": "FAILED", "error": str(e), "tx_id": tx_id}

        finally:
            conn.close()

    # ----------------------------
    # EVENT EMITTER (TELEGRAM / LOG / FUTURE WEBHOOK)
    # ----------------------------

    def _emit_event(self, event: Dict[str, Any]):
        try:
            with open("omega_router_events.log", "a") as f:
                f.write(f"{datetime.utcnow().isoformat()} | {event}\n")

            log.info(f"EVENT_EMITTED: {event['type']} {event['tx_id']}")

        except Exception as e:
            log.error(f"EVENT_EMIT_FAILED: {e}")


# ----------------------------
# CLI WRAPPER
# ----------------------------

if __name__ == "__main__":
    import sys
    from decimal import Decimal

    if len(sys.argv) < 4:
        print("Usage: omega_money_router.py <sender> <receiver> <amount>")
        sys.exit(1)

    sender = sys.argv[1]
    receiver = sys.argv[2]
    amount = Decimal(sys.argv[3])

    router = OmegaMoneyRouter(DB_URL)

    result = router.transfer(sender, receiver, amount)

    print(result)
