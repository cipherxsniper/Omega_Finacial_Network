#!/usr/bin/env python3
"""
=============================================================
OMEGA POSTGRESQL QUERY LAYER
=============================================================
Read-only. No schema changes. No table creation.
Aggregates data from omega_bank and omega_ledger databases.

Import this module wherever DB access is needed:
    from omega_postgres import get_accounts, get_balances, get_ledger
=============================================================
"""

import os
import logging
from datetime import datetime
from typing import Optional

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger("omega_postgres")

# =============================================================
# CONNECTION CONFIG
# =============================================================

DB_CONFIG = {
    "dbname":   os.getenv("OMEGA_DB_NAME", "omega_bank"),
    "user":     os.getenv("OMEGA_DB_USER", "postgres"),
    "password": os.getenv("OMEGA_DB_PASS", ""),
    "host":     os.getenv("OMEGA_DB_HOST", "127.0.0.1"),
    "port":     int(os.getenv("OMEGA_DB_PORT", "5432")),
}


def db() -> psycopg2.extensions.connection:
    """Open and return a new DB connection."""
    return psycopg2.connect(**DB_CONFIG)


def db_alive() -> bool:
    """Ping the database. Returns True if reachable."""
    try:
        conn = db()
        conn.close()
        return True
    except Exception as e:
        log.warning(f"DB ping failed: {e}")
        return False


# =============================================================
# ACCOUNTS
# =============================================================

def get_accounts(limit: int = 100) -> list[dict]:
    """
    Returns list of account records.
    Reads from: accounts table.
    """
    try:
        conn = db()
        cur  = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT id, name, type, created_at
            FROM accounts
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        log.error(f"get_accounts error: {e}")
        return []


def get_account_by_id(account_id: str) -> Optional[dict]:
    """Fetch single account by ID."""
    try:
        conn = db()
        cur  = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT id, name, type, created_at
            FROM accounts
            WHERE id = %s
        """, (account_id,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        return dict(row) if row else None
    except Exception as e:
        log.error(f"get_account_by_id error: {e}")
        return None


# =============================================================
# WALLETS + BALANCES
# =============================================================

def get_balances() -> list[tuple]:
    """
    Compute wallet balances from ledger_entries.
    Returns: [(wallet_id, balance), ...]
    Sorted by balance DESC.
    """
    try:
        conn = db()
        cur  = conn.cursor()
        cur.execute("""
            SELECT
                wallet_id,
                SUM(CASE WHEN direction = 'CREDIT' THEN amount ELSE 0 END)
              - SUM(CASE WHEN direction = 'DEBIT'  THEN amount ELSE 0 END) AS balance
            FROM ledger_entries
            GROUP BY wallet_id
            ORDER BY balance DESC
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        log.error(f"get_balances error: {e}")
        return []


def get_wallet_balance(wallet_id: str) -> float:
    """Compute balance for a specific wallet."""
    try:
        conn = db()
        cur  = conn.cursor()
        cur.execute("""
            SELECT
                SUM(CASE WHEN direction = 'CREDIT' THEN amount ELSE 0 END)
              - SUM(CASE WHEN direction = 'DEBIT'  THEN amount ELSE 0 END) AS balance
            FROM ledger_entries
            WHERE wallet_id = %s
        """, (wallet_id,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        return float(row[0] or 0) if row else 0.0
    except Exception as e:
        log.error(f"get_wallet_balance error: {e}")
        return 0.0


def get_total_balance() -> float:
    """Sum of all wallet balances."""
    rows = get_balances()
    return sum(float(r[1] or 0) for r in rows)


# =============================================================
# LEDGER
# =============================================================

def get_ledger(limit: int = 20, wallet_id: Optional[str] = None) -> list[dict]:
    """
    Returns latest ledger entries.
    Optionally filtered by wallet_id.
    """
    try:
        conn = db()
        cur  = conn.cursor(cursor_factory=RealDictCursor)
        if wallet_id:
            cur.execute("""
                SELECT id, wallet_id, direction, amount, created_at
                FROM ledger_entries
                WHERE wallet_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (wallet_id, limit))
        else:
            cur.execute("""
                SELECT id, wallet_id, direction, amount, created_at
                FROM ledger_entries
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        log.error(f"get_ledger error: {e}")
        return []


def get_ledger_stats() -> dict:
    """Aggregate ledger statistics."""
    try:
        conn = db()
        cur  = conn.cursor()
        cur.execute("""
            SELECT
                COUNT(*)                    AS total_entries,
                SUM(CASE WHEN direction = 'CREDIT' THEN amount ELSE 0 END) AS total_credits,
                SUM(CASE WHEN direction = 'DEBIT'  THEN amount ELSE 0 END) AS total_debits,
                COUNT(DISTINCT wallet_id)   AS unique_wallets,
                MIN(created_at)             AS oldest_entry,
                MAX(created_at)             AS newest_entry
            FROM ledger_entries
        """)
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            return {}
        return {
            "total_entries":    int(row[0] or 0),
            "total_credits":    float(row[1] or 0),
            "total_debits":     float(row[2] or 0),
            "net_position":     float((row[1] or 0) - (row[2] or 0)),
            "unique_wallets":   int(row[3] or 0),
            "oldest_entry":     str(row[4]) if row[4] else None,
            "newest_entry":     str(row[5]) if row[5] else None,
        }
    except Exception as e:
        log.error(f"get_ledger_stats error: {e}")
        return {}


# =============================================================
# TRANSACTION HISTORY
# =============================================================

def get_transaction_history(
    wallet_id: Optional[str] = None,
    direction: Optional[str] = None,
    since: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """
    Flexible transaction query with optional filters.

    Args:
        wallet_id:  Filter by wallet
        direction:  'CREDIT' or 'DEBIT'
        since:      ISO timestamp string (e.g. '2025-01-01')
        limit:      Max results
    """
    try:
        conn = db()
        cur  = conn.cursor(cursor_factory=RealDictCursor)

        clauses = []
        params  = []

        if wallet_id:
            clauses.append("wallet_id = %s")
            params.append(wallet_id)
        if direction and direction.upper() in ("CREDIT", "DEBIT"):
            clauses.append("direction = %s")
            params.append(direction.upper())
        if since:
            clauses.append("created_at >= %s")
            params.append(since)

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(limit)

        cur.execute(f"""
            SELECT id, wallet_id, direction, amount, created_at
            FROM ledger_entries
            {where}
            ORDER BY created_at DESC
            LIMIT %s
        """, params)

        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        log.error(f"get_transaction_history error: {e}")
        return []


# =============================================================
# SYSTEM SNAPSHOT
# =============================================================

def system_snapshot() -> dict:
    """
    Full system financial snapshot.
    Used by the CEO Telegram dashboard.
    """
    accounts = get_accounts(50)
    balances = get_balances()
    ledger   = get_ledger(10)
    stats    = get_ledger_stats()
    total    = get_total_balance()

    return {
        "snapshot_time":    datetime.utcnow().isoformat(),
        "db_alive":         db_alive(),
        "accounts":         accounts,
        "total_accounts":   len(accounts),
        "balances":         [{"wallet_id": r[0], "balance": float(r[1] or 0)} for r in balances],
        "total_wallets":    len(balances),
        "total_balance":    total,
        "ledger_recent":    ledger,
        "ledger_stats":     stats,
    }


# =============================================================
# RECONCILIATION CHECK
# =============================================================

def reconciliation_check() -> dict:
    """
    Checks for common ledger anomalies.
    Returns a report dict with any flags.
    """
    issues = []
    stats  = get_ledger_stats()

    if not stats:
        return {"status": "ERROR", "issues": ["Cannot reach database"]}

    total_credits = stats.get("total_credits", 0)
    total_debits  = stats.get("total_debits",  0)
    net           = total_credits - total_debits

    if net < 0:
        issues.append(f"NET NEGATIVE: total debits exceed credits by {abs(net):,.2f}")

    # Check for zero-balance wallets that have entries
    balances = get_balances()
    zero_wallets = [str(r[0]) for r in balances if float(r[1] or 0) == 0]
    if zero_wallets:
        issues.append(f"Zero-balance wallets with entries: {', '.join(zero_wallets[:5])}")

    return {
        "status":         "CLEAN" if not issues else "FLAGGED",
        "net_position":   net,
        "total_credits":  total_credits,
        "total_debits":   total_debits,
        "issues":         issues,
        "checked_at":     datetime.utcnow().isoformat(),
    }


# =============================================================
# CLI (for manual testing)
# =============================================================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("\n=== OMEGA DB QUERY LAYER TEST ===\n")

    print("DB alive:", db_alive())

    snap = system_snapshot()
    print(f"Accounts:      {snap['total_accounts']}")
    print(f"Wallets:       {snap['total_wallets']}")
    print(f"Total Balance: {snap['total_balance']:,.2f}")
    print(f"Ledger Stats:  {snap['ledger_stats']}")

    recon = reconciliation_check()
    print(f"\nReconciliation: {recon['status']}")
    for issue in recon.get("issues", []):
        print(f"  ⚠️  {issue}")
