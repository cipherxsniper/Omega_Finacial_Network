import os
import psycopg2

def get_columns(cur, table):
    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = %s
    """, (table,))
    return [r[0] for r in cur.fetchall()]

from decimal import Decimal
from collections import defaultdict

BANK_DSN = os.getenv("OMEGA_BANK_PG", "dbname=omega_bank host=localhost port=5432")
LEDGER_DSN = os.getenv("OMEGA_LEDGER_PG", "dbname=omega_ledger host=localhost port=5432")

FS_FILE = "fs_accounts.txt"


def load_fs_accounts():
    if not os.path.exists(FS_FILE):
        return set()
    with open(FS_FILE, "r") as f:
        return set(line.strip() for line in f if line.strip())


def load_psql_accounts(conn, table, column):
    cur = conn.cursor()
    cur.execute(f"SELECT DISTINCT {column} FROM {table} WHERE {column} IS NOT NULL;")
    rows = cur.fetchall()
    return set(str(r[0]) for r in rows if r and r[0])


def load_ledger_balances(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT wallet_id, COALESCE(SUM(amount),0)
        FROM ledger_events
        GROUP BY wallet_id;
    """)
    return {str(r[0]): Decimal(str(r[1])) for r in cur.fetchall()}


def load_bank_balances(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT wallet_id, COALESCE(balance,0)
        FROM wallets;
    """)
    return {str(r[0]): Decimal(str(r[1])) for r in cur.fetchall()}


def run_scan():
    bank_conn = psycopg2.connect(BANK_DSN)
    ledger_conn = psycopg2.connect(LEDGER_DSN)

    fs_accounts = load_fs_accounts()
    bank_accounts = load_psql_accounts(bank_conn, "wallets", "wallet_id")
    ledger_accounts = load_psql_accounts(ledger_conn, "ledger_events", "wallet_id")

    bank_balances = load_bank_balances(bank_conn)
    ledger_balances = load_ledger_balances(ledger_conn)

    all_accounts = fs_accounts | bank_accounts | ledger_accounts

    usd_total = Decimal("0")

    projection = {}

    for acc in all_accounts:
        bank_bal = bank_balances.get(acc, Decimal("0"))
        ledger_bal = ledger_balances.get(acc, Decimal("0"))

        # canonical truth = ledger-first reconciliation model
        final_bal = ledger_bal if ledger_bal != 0 else bank_bal

        projection[acc] = {
            "bank_balance": str(bank_bal),
            "ledger_balance": str(ledger_bal),
            "final_usd": str(final_bal)
        }

        usd_total += final_bal

    snapshot = {
        "total_accounts": len(all_accounts),
        "usd_total_system": str(usd_total),
        "wallet_projection": projection
    }

    return snapshot


if __name__ == "__main__":
    snap = run_scan()
    print("🔱 OMEGA GLOBAL BANK SNAPSHOT")
    print(snap)
