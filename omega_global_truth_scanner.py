import os
import json
import psycopg2
from decimal import Decimal
from pathlib import Path

DB_LEDGER = os.getenv("OMEGA_LEDGER_DB", "dbname=omega_ledger")
DB_BANK = os.getenv("OMEGA_BANK_DB", "dbname=omega_bank")

# ----------------------------
# SAFE SCHEMA DISCOVERY
# ----------------------------
def get_columns(cur, table):
    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = %s
    """, (table,))
    return [r[0] for r in cur.fetchall()]

# ----------------------------
# BANK SCAN (AUTO-COLUMN RESOLVE)
# ----------------------------
def scan_table(cur, table):
    cols = get_columns(cur, table)

    id_col = None
    balance_col = None

    for c in cols:
        if "wallet" in c or "account" in c:
            id_col = c
        if "balance" in c or "amount" in c:
            balance_col = c

    if not id_col:
        return {}

    query = f"SELECT {id_col}, COALESCE({balance_col}, 0) FROM {table}"
    cur.execute(query)

    return {r[0]: float(r[1]) for r in cur.fetchall()}

# ----------------------------
# LEDGER SCAN (TRUTH SOURCE)
# ----------------------------
def scan_ledger(cur):
    cur.execute("""
        SELECT payload
        FROM ledger_events
    """)
    rows = cur.fetchall()

    balances = {}

    for r in rows:
        try:
            payload = r[0]
            if isinstance(payload, str):
                payload = json.loads(payload)

            wid = payload.get("wallet_id") or payload.get("account_id")
            amt = payload.get("amount", 0)

            if wid:
                balances[wid] = balances.get(wid, 0) + float(amt)

        except Exception:
            continue

    return balances

# ----------------------------
# GLOBAL SCAN ENGINE
# ----------------------------
def run_global_scan():
    bank_conn = psycopg2.connect(DB_BANK)
    ledger_conn = psycopg2.connect(DB_LEDGER)

    bank_cur = bank_conn.cursor()
    ledger_cur = ledger_conn.cursor()

    bank_accounts = scan_table(bank_cur, "wallets")
    ledger_balances = scan_ledger(ledger_cur)

    all_accounts = set(list(bank_accounts.keys()) + list(ledger_balances.keys()))

    usd_total = sum(bank_accounts.get(a, 0) + ledger_balances.get(a, 0) for a in all_accounts)

    snapshot = {
        "accounts_total": len(all_accounts),
        "usd_total_system": usd_total,
        "bank_accounts": bank_accounts,
        "ledger_accounts": ledger_balances
    }

    bank_conn.close()
    ledger_conn.close()

    return snapshot


if __name__ == "__main__":
    snap = run_global_scan()
    print(json.dumps(snap, indent=2))
