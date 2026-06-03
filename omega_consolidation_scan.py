#!/usr/bin/env python3
"""
omega_consolidation_scan.py
Scans omega_bank (and omega_ledger if present) for all accounts,
wallets, and floating balances, then prints a consolidated report.
"""

import psycopg2
import psycopg2.extras
import json
from decimal import Decimal
from datetime import datetime

# ── CONFIG ────────────────────────────────────────────────────────────────────
DB_CONFIGS = [
    {"dbname": "omega_bank",   "user": "omega", "host": "localhost"},
    {"dbname": "omega_ledger", "user": "omega", "host": "localhost"},
]

# Tables to scan per database — (table, id_col, balance_col)
SCAN_TARGETS = {
    "omega_bank": [
        ("accounts",             "account_id",    "balance"),
        ("wallets",              "wallet_id",     "balance"),
        ("treasury_accounts",   "account_id",    "balance"),
        ("treasury_reserve",    "account_id",    "balance"),
        ("treasury_state",      "account_id",    "balance"),
        ("credit_lines",        "account_id",    "credit_limit"),
        ("reserve_segments",    "segment_id",    "amount"),
        ("pending_holds",       "hold_id",       "amount"),
        ("auth_holds",          "hold_id",       "amount"),
        ("payment_transactions","transaction_id","amount"),
        ("settlement_queue",    "job_id",        "amount"),
        ("ledger_entries",      "entry_id",      "amount"),
        ("currency_treasury",   "treasury_id",   "balance"),
    ],
    "omega_ledger": [
        ("accounts",            "account_id",    "balance"),
        ("wallets",             "wallet_id",     "balance"),
        ("ledger_entries",      "entry_id",      "amount"),
        ("ledger_transactions", "txn_id",        "amount"),
    ],
}

# ── HELPERS ───────────────────────────────────────────────────────────────────
def connect(cfg: dict):
    try:
        return psycopg2.connect(**cfg)
    except psycopg2.OperationalError:
        return None

def table_exists(cur, table: str) -> bool:
    cur.execute(
        "SELECT 1 FROM information_schema.tables "
        "WHERE table_schema='public' AND table_name=%s",
        (table,)
    )
    return cur.fetchone() is not None

def col_exists(cur, table: str, col: str) -> bool:
    cur.execute(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name=%s AND column_name=%s",
        (table, col)
    )
    return cur.fetchone() is not None

def scan_table(cur, table: str, id_col: str, bal_col: str) -> list[dict]:
    if not table_exists(cur, table):
        return []
    if not col_exists(cur, table, id_col) or not col_exists(cur, table, bal_col):
        return []
    cur.execute(f'SELECT "{id_col}", "{bal_col}" FROM "{table}" WHERE "{bal_col}" IS NOT NULL')
    rows = cur.fetchall()
    return [{"id": str(r[0]), "balance": Decimal(str(r[1]))} for r in rows]

def scan_ledger_postings(cur) -> Decimal:
    """Sum unmatched/floating entries in ledger_postings if it exists."""
    if not table_exists(cur, "ledger_postings"):
        return Decimal(0)
    if col_exists(cur, "ledger_postings", "amount"):
        cur.execute('SELECT COALESCE(SUM(amount), 0) FROM ledger_postings')
        return Decimal(str(cur.fetchone()[0]))
    return Decimal(0)

# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "databases": {},
        "grand_total": Decimal(0),
    }

    for cfg in DB_CONFIGS:
        db = cfg["dbname"]
        conn = connect(cfg)
        if conn is None:
            print(f"⚠  Could not connect to {db} — skipping.")
            continue

        print(f"\n🔍 Scanning {db}...")
        db_report = {"tables": {}, "db_total": Decimal(0)}
        cur = conn.cursor()
        targets = SCAN_TARGETS.get(db, [])

        for (table, id_col, bal_col) in targets:
            rows = scan_table(cur, table, id_col, bal_col)
            if not rows:
                continue
            table_total = sum(r["balance"] for r in rows)
            db_report["tables"][table] = {
                "row_count": len(rows),
                "total":     table_total,
                "rows":      rows,
            }
            db_report["db_total"] += table_total
            print(f"  ✓ {table:<35} rows={len(rows):>4}  total={table_total:>20,.6f}")

        # Check for floating ledger postings
        floating = scan_ledger_postings(cur)
        if floating:
            db_report["tables"]["ledger_postings (float)"] = {
                "row_count": 1,
                "total": floating,
                "rows": [{"id": "SUM", "balance": floating}],
            }
            db_report["db_total"] += floating
            print(f"  ✓ {'ledger_postings (float)':<35} total={floating:>20,.6f}")

        cur.close()
        conn.close()

        report["databases"][db] = db_report
        report["grand_total"] += db_report["db_total"]
        print(f"  └─ {db} subtotal: {db_report['db_total']:,.6f}")

    # ── PRINT SUMMARY ─────────────────────────────────────────────────────────
    print("\n" + "═" * 70)
    print("🔱 OMEGA CONSOLIDATION REPORT")
    print("═" * 70)
    for db, data in report["databases"].items():
        print(f"\n  DATABASE: {db}")
        for tbl, info in data["tables"].items():
            print(f"    {tbl:<40} {info['total']:>20,.6f}  ({info['row_count']} rows)")
        print(f"  {'SUBTOTAL':<40} {data['db_total']:>20,.6f}")
    print("\n" + "─" * 70)
    print(f"  {'GRAND TOTAL (all databases)':<40} {report['grand_total']:>20,.6f}")
    print("─" * 70)

    # ── DETECT ANOMALIES ──────────────────────────────────────────────────────
    print("\n🔎 Anomaly Check:")
    anomalies = []
    for db, data in report["databases"].items():
        for tbl, info in data["tables"].items():
            for row in info["rows"]:
                if row["balance"] < 0:
                    anomalies.append(f"  NEGATIVE: {db}.{tbl} id={row['id']} bal={row['balance']}")
                if row["balance"] > Decimal("1e12"):
                    anomalies.append(f"  LARGE:    {db}.{tbl} id={row['id']} bal={row['balance']}")
    if anomalies:
        for a in anomalies:
            print(a)
    else:
        print("  No anomalies detected.")

    # ── SAVE JSON REPORT ──────────────────────────────────────────────────────
    out = {
        "generated_at": report["generated_at"],
        "grand_total": str(report["grand_total"]),
        "databases": {
            db: {
                "db_total": str(data["db_total"]),
                "tables": {
                    tbl: {
                        "row_count": info["row_count"],
                        "total": str(info["total"]),
                        "rows": [{"id": r["id"], "balance": str(r["balance"])} for r in info["rows"]],
                    }
                    for tbl, info in data["tables"].items()
                },
            }
            for db, data in report["databases"].items()
        },
    }
    fname = f"omega_consolidation_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    with open(fname, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\n📄 Full report saved → {fname}")

if __name__ == "__main__":
    main()
