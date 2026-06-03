import os
import sqlite3
import psycopg2
from decimal import Decimal, InvalidOperation
from collections import defaultdict

# -----------------------------
# SAFE HELPERS
# -----------------------------

def safe_decimal(val):
    try:
        if val is None:
            return Decimal("0")
        return Decimal(str(val))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def get_columns(cur, table):
    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = %s
    """, (table,))
    return [r[0] for r in cur.fetchall()]


def pick_first(columns, candidates):
    for c in candidates:
        if c in columns:
            return c
    return None


# -----------------------------
# POSTGRES SCAN (SAFE INTROSPECTION)
# -----------------------------

def scan_postgres(conn, table):
    cur = conn.cursor()
    cols = get_columns(cur, table)

    if not cols:
        return {}, []

    def pick_first(cols, candidates):
        for c in candidates:
            if c in cols:
                return c
        return None

    id_col = pick_first(cols, ["wallet_id", "account_id", "id"])
    bal_col = pick_first(cols, ["balance", "amount", "usd_balance", "total", "value"])

    if not id_col:
        return {}, cols

    query = f"SELECT {id_col}" + (f", {bal_col}" if bal_col else "") + f" FROM {table}"
    cur.execute(query)

    rows = cur.fetchall()

    accounts = {}

    for r in rows:
        acc_id = r[0]
        bal = Decimal("0")

        if len(r) > 1:
            try:
                bal = safe_decimal(r[1])
            except:
                bal = Decimal("0")

        accounts[str(acc_id)] = accounts.get(str(acc_id), Decimal("0")) + bal

    return accounts, cols
    cur = conn.cursor()
    cols = get_columns(cur, table)

    if not cols:
        return [], {}

    id_col = pick_first(cols, ["wallet_id", "account_id", "id"])
    bal_col = pick_first(cols, ["balance", "amount", "usd_balance", "total", "value"])

    if not id_col:
        return [], {}

    query = f'SELECT {id_col}' + (f', {bal_col}' if bal_col else '') + f' FROM {table}'
    cur.execute(query)

    rows = cur.fetchall()

    accounts = {}
    for r in rows:
        acc_id = r[0]
        bal = safe_decimal(r[1]) if len(r) > 1 else Decimal("0")
        accounts[str(acc_id)] = bal

    return accounts, cols


# -----------------------------
# SQLITE SCAN
# -----------------------------

def scan_sqlite(db_path):
    if not os.path.exists(db_path):
        return {}

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cur.fetchall()]

    result = {}

    for t in tables:
        cur.execute(f"PRAGMA table_info({t})")
        cols = [c[1] for c in cur.fetchall()]

        id_col = pick_first(cols, ["wallet_id", "account_id", "id"])
        bal_col = pick_first(cols, ["balance", "amount", "usd_balance"])

        if not id_col:
            continue

        q = f"SELECT {id_col}" + (f", {bal_col}" if bal_col else "") + f" FROM {t}"
        try:
            cur.execute(q)
            rows = cur.fetchall()

            for r in rows:
                acc = str(r[0])
                bal = safe_decimal(r[1]) if len(r) > 1 else Decimal("0")

                result[acc] = result.get(acc, Decimal("0")) + bal

        except Exception:
            continue

    conn.close()
    return result


# -----------------------------
# GLOBAL SCANNER
# -----------------------------

def run_scan():
    pg_conn = psycopg2.connect(
        dbname=os.getenv("OMEGA_DB", "omega_ledger"),
        user=os.getenv("OMEGA_USER", "postgres"),
        password=os.getenv("OMEGA_PASS", ""),
        host=os.getenv("OMEGA_HOST", "localhost"),
        port=os.getenv("OMEGA_PORT", "5432"),
    )

    bank_tables = ["wallets", "accounts", "users"]
    ledger_tables = ["ledger_events", "ledger_entries"]

    bank_accounts = {}
    ledger_accounts = {}

    # POSTGRES BANK SCAN
    for t in bank_tables:
        accs, _ = scan_postgres(pg_conn, t)
        for k, v in accs.items():
            bank_accounts[k] = bank_accounts.get(k, Decimal("0")) + v

    # POSTGRES LEDGER SCAN
    for t in ledger_tables:
        accs, _ = scan_postgres(pg_conn, t)
        for k, v in accs.items():
            ledger_accounts[k] = ledger_accounts.get(k, Decimal("0")) + v

    pg_conn.close()

    # SQLITE SCAN
    sqlite_accounts = scan_sqlite(
        "/data/data/com.termux/files/home/Omega-Production/omega_bank/omega_ledger.db"
    )

    # MERGE ALL SOURCES
    all_accounts = defaultdict(lambda: Decimal("0"))

    for k, v in bank_accounts.items():
        all_accounts[k] += v
    for k, v in ledger_accounts.items():
        all_accounts[k] += v
    for k, v in sqlite_accounts.items():
        all_accounts[k] += v

    # SUMMARY
    total_accounts = len(all_accounts)
    total_usd = sum(all_accounts.values(), Decimal("0"))

    snapshot = {
        "accounts": total_accounts,
        "usd_total": str(total_usd),
        "wallet_map": {k: str(v) for k, v in all_accounts.items()}
    }

    return snapshot


# -----------------------------
# EXEC
# -----------------------------

if __name__ == "__main__":
    snap = run_scan()
    print("🔱 OMEGA GLOBAL TRUTH SNAPSHOT")
    print(snap)
