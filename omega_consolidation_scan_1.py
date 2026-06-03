#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║          OMEGA FINANCIAL CONSOLIDATION SCANNER  v3              ║
║     Filesystem · omega_bank · omega_ledger · Full Audit         ║
╚══════════════════════════════════════════════════════════════════╝
"""

import os
import sys
import json
import psycopg2
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from pathlib import Path

# ─────────────────────────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────────────────────────
FS_SCAN_ROOTS = [
    "/data/data/com.termux/files/home/Omega-Production/omega_bank",
    "/data/data/com.termux/files/home/Omega-Production",
    os.path.expanduser("~/Omega-Production/omega_bank"),
    os.path.expanduser("~/Omega-Production"),
]

DB_CONFIGS = [
    {"dbname": "omega_bank",   "user": "omega",   "host": "localhost"},
    {"dbname": "omega_bank",   "user": "u0_a253", "host": "localhost"},  # fallback owner
    {"dbname": "omega_ledger", "user": "omega",   "host": "localhost"},
    {"dbname": "omega_ledger", "user": "u0_a253", "host": "localhost"},  # fallback owner
]

# (table, id_col, balance_col)
DB_SCAN_TARGETS = {
    "omega_bank": [
        ("accounts",                 "account_id",     "balance"),
        ("wallets",                  "wallet_id",      "balance"),
        ("treasury_accounts",        "account_id",     "balance"),
        ("treasury_reserve",         "account_id",     "balance"),
        ("treasury_state",           "account_id",     "balance"),
        ("treasury_state_projection","account_id",     "balance"),
        ("currency_treasury",        "treasury_id",    "balance"),
        ("wallet_state_projection",  "wallet_id",      "balance"),
        ("omega_financial_map",      "account_id",     "balance"),
        ("credit_lines",             "account_id",     "credit_limit"),
        ("overdraft_limits",         "account_id",     "limit_amount"),
        ("reserve_segments",         "segment_id",     "amount"),
        ("reserve_locks",            "lock_id",        "amount"),
        ("pending_holds",            "hold_id",        "amount"),
        ("auth_holds",               "hold_id",        "amount"),
        ("authorization_holds",      "hold_id",        "amount"),
        ("payment_transactions",     "transaction_id", "amount"),
        ("payment_settlements",      "settlement_id",  "amount"),
        ("settlement_batches",       "batch_id",       "total_amount"),
        ("settlement_queue",         "job_id",         "amount"),
        ("ledger_entries",           "entry_id",       "amount"),
        ("ledger_postings",          "posting_id",     "amount"),
        ("ledger_transactions",      "txn_id",         "amount"),
        ("ach_wire_events",          "event_id",       "amount"),
        ("interchange_fee_events",   "event_id",       "fee_amount"),
        ("processed_transactions",   "transaction_id", "amount"),
        ("fx_logs",                  "log_id",         "amount"),
        ("settlement_queue",         "job_id",         "amount"),
    ],
    "omega_ledger": [
        ("accounts",            "account_id", "balance"),
        ("wallets",             "wallet_id",  "balance"),
        ("ledger_entries",      "entry_id",   "amount"),
        ("ledger_transactions", "txn_id",     "amount"),
        ("ledger_postings",     "posting_id", "amount"),
    ],
}

# ─────────────────────────────────────────────────────────────────
#  TERMINAL COLOURS
# ─────────────────────────────────────────────────────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    CYAN   = "\033[96m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    RED    = "\033[91m"
    BLUE   = "\033[94m"
    WHITE  = "\033[97m"
    GOLD   = "\033[33m"

def hdr(text):  print(f"\n{C.BOLD}{C.CYAN}{text}{C.RESET}")
def ok(text):   print(f"  {C.GREEN}✓{C.RESET} {text}")
def warn(text): print(f"  {C.YELLOW}⚠{C.RESET}  {text}")
def err(text):  print(f"  {C.RED}✗{C.RESET} {text}")
def dim(text):  print(f"  {C.DIM}{text}{C.RESET}")

def fmt_amt(d: Decimal) -> str:
    return f"{C.GOLD}{d:>26,.6f}{C.RESET}"

def fmt_usd(d: Decimal) -> str:
    return f"${d:,.2f}"

# ─────────────────────────────────────────────────────────────────
#  FILESYSTEM SCANNER
# ─────────────────────────────────────────────────────────────────
FS_BALANCE_KEYS = {
    "balance", "amount", "total", "value", "capital",
    "credit", "reserve", "treasury", "funds", "usd_total",
}

def extract_numeric(val) -> Decimal | None:
    if val is None:
        return None
    try:
        d = Decimal(str(val))
        if d != 0:
            return d
    except InvalidOperation:
        pass
    return None

def scan_json_file(path: Path) -> list[dict]:
    findings = []
    try:
        with open(path) as f:
            data = json.load(f)
        _recurse_json(data, str(path), [], findings)
    except Exception:
        pass
    return findings

def _recurse_json(obj, source, key_path, findings):
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = k.lower()
            if any(kl == bk or kl.endswith(f"_{bk}") for bk in FS_BALANCE_KEYS):
                d = extract_numeric(v)
                if d:
                    findings.append({
                        "source": source,
                        "key":    ".".join(key_path + [k]),
                        "value":  d,
                    })
            _recurse_json(v, source, key_path + [k], findings)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _recurse_json(item, source, key_path + [str(i)], findings)

def scan_filesystem(roots: list[str]) -> dict:
    hdr("━━  FILESYSTEM SCAN")
    result = {"roots_found": [], "files_scanned": 0, "findings": [], "total": Decimal(0)}

    for root in roots:
        p = Path(root)
        if not p.exists():
            dim(f"  Not found: {root}")
            continue
        result["roots_found"].append(root)
        print(f"  {C.BLUE}📁{C.RESET} Scanning {C.WHITE}{root}{C.RESET}")

        json_files = list(p.rglob("*.json"))
        print(f"     Found {len(json_files)} JSON files")

        for jf in json_files:
            findings = scan_json_file(jf)
            result["files_scanned"] += 1
            for f in findings:
                result["findings"].append(f)
                result["total"] += f["value"]
                rel = str(jf).replace(root, "").lstrip("/")
                ok(f"{rel:<55} {f['key']:<30} {fmt_amt(f['value'])}")

    if not result["roots_found"]:
        warn("No filesystem roots were accessible.")
    elif not result["findings"]:
        dim("  No non-zero balance values found in JSON files.")

    print(f"\n  {'Filesystem subtotal':<50} {fmt_amt(result['total'])}")
    return result

# ─────────────────────────────────────────────────────────────────
#  DATABASE SCANNER
# ─────────────────────────────────────────────────────────────────
def db_connect(cfg: dict):
    try:
        conn = psycopg2.connect(connect_timeout=5, **cfg)
        return conn
    except psycopg2.OperationalError:
        return None

def get_cols(cur, table: str) -> set:
    cur.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name=%s", (table,)
    )
    return {r[0] for r in cur.fetchall()}

def table_exists(cur, table: str) -> bool:
    cur.execute(
        "SELECT 1 FROM information_schema.tables "
        "WHERE table_schema='public' AND table_name=%s", (table,)
    )
    return cur.fetchone() is not None

def first_col(cur, table: str) -> str | None:
    cur.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name=%s "
        "ORDER BY ordinal_position LIMIT 1", (table,)
    )
    row = cur.fetchone()
    return row[0] if row else None

def scan_table(cur, table: str, id_col: str, bal_col: str) -> list[dict]:
    if not table_exists(cur, table):
        return []
    cols = get_cols(cur, table)
    if id_col not in cols:
        id_col = first_col(cur, table)
        if not id_col:
            return []
    if bal_col not in cols:
        return []
    try:
        cur.execute(
            f'SELECT "{id_col}", "{bal_col}" FROM "{table}" '
            f'WHERE "{bal_col}" IS NOT NULL '
            f'AND CAST("{bal_col}" AS NUMERIC) != 0'
        )
        return [{"id": str(r[0]), "balance": Decimal(str(r[1]))} for r in cur.fetchall()]
    except Exception as e:
        warn(f"{table}: {e}")
        return []

def auto_discover_tables(cur, already_scanned: set) -> dict:
    cur.execute(
        "SELECT table_name, column_name FROM information_schema.columns "
        "WHERE table_schema='public' "
        "AND column_name IN ('balance','amount','total_amount','fee_amount','credit_limit','limit_amount') "
        "ORDER BY table_name, column_name"
    )
    first_col_map = {}
    for tbl, col in cur.fetchall():
        if tbl not in first_col_map:
            first_col_map[tbl] = col

    results = {}
    for tbl, col in first_col_map.items():
        if tbl in already_scanned:
            continue
        try:
            cur.execute(f'SELECT COALESCE(SUM("{col}"), 0) FROM "{tbl}"')
            total = Decimal(str(cur.fetchone()[0]))
            if total == 0:
                continue
            cur.execute(f'SELECT COUNT(*) FROM "{tbl}" WHERE "{col}" IS NOT NULL AND CAST("{col}" AS NUMERIC) != 0')
            count = cur.fetchone()[0]
            results[tbl] = {
                "row_count": count,
                "total":     total,
                "rows":      [{"id": "SUM", "balance": total}],
                "auto":      True,
            }
            ok(f"  {C.DIM}[auto]{C.RESET} {tbl:<38} rows={count:>4}  {fmt_amt(total)}")
        except Exception:
            continue
    return results

def scan_database(db_name: str, configs: list[dict], targets: list) -> dict | None:
    hdr(f"━━  DATABASE: {db_name}")

    # Try each config until one connects
    conn = None
    connected_user = None
    for cfg in configs:
        if cfg["dbname"] != db_name:
            continue
        conn = db_connect(cfg)
        if conn:
            connected_user = cfg["user"]
            break

    if not conn:
        err(f"Could not connect to {db_name} (tried all users)")
        return None

    print(f"  {C.GREEN}Connected{C.RESET} as {C.WHITE}{connected_user}{C.RESET}@{db_name}")

    tables_out = {}
    db_total   = Decimal(0)
    cur        = conn.cursor()

    # Explicit targets
    for (table, id_col, bal_col) in targets:
        rows = scan_table(cur, table, id_col, bal_col)
        if not rows:
            continue
        total = sum(r["balance"] for r in rows)
        tables_out[table] = {"row_count": len(rows), "total": total, "rows": rows, "auto": False}
        db_total += total
        ok(f"{table:<42} rows={len(rows):>4}  {fmt_amt(total)}")

    # Auto-discover anything missed
    print(f"\n  {C.DIM}Auto-discovering unlisted tables...{C.RESET}")
    extra = auto_discover_tables(cur, set(tables_out.keys()))
    for k, v in extra.items():
        tables_out[k] = v
        db_total += v["total"]

    # Double-entry net check on ledger_postings
    if table_exists(cur, "ledger_postings"):
        cols = get_cols(cur, "ledger_postings")
        if "entry_type" in cols and "amount" in cols:
            try:
                cur.execute("""
                    SELECT
                        COALESCE(SUM(CASE WHEN entry_type='debit'  THEN amount ELSE 0 END), 0),
                        COALESCE(SUM(CASE WHEN entry_type='credit' THEN amount ELSE 0 END), 0)
                    FROM ledger_postings
                """)
                debits, credits = cur.fetchone()
                net = Decimal(str(debits)) - Decimal(str(credits))
                colour = C.RED if abs(net) > 1 else C.GREEN
                print(f"\n  {C.BOLD}Ledger Double-Entry Check{C.RESET}")
                print(f"    Debits : {fmt_amt(Decimal(str(debits)))}")
                print(f"    Credits: {fmt_amt(Decimal(str(credits)))}")
                print(f"    Net    : {colour}{net:>26,.6f}{C.RESET}  {'⚠ IMBALANCE' if abs(net) > 1 else '✓ balanced'}")
            except Exception:
                pass

    cur.close()
    conn.close()

    print(f"\n  {C.BOLD}{'Subtotal':<44}{C.RESET} {fmt_amt(db_total)}")
    return {"db_total": db_total, "tables": tables_out, "user": connected_user}

# ─────────────────────────────────────────────────────────────────
#  ANOMALY ENGINE
# ─────────────────────────────────────────────────────────────────
def check_anomalies(all_data: dict) -> list[str]:
    issues = []
    for source, data in all_data.items():
        tables = data.get("tables", {})
        for tbl, info in tables.items():
            for row in info.get("rows", []):
                b = row["balance"]
                if b < 0:
                    issues.append(f"{C.RED}NEGATIVE {C.RESET} {source}.{tbl}  id={row['id']}  {b:,.6f}")
                if b > Decimal("5e10"):
                    issues.append(f"{C.YELLOW}VERY LARGE{C.RESET} {source}.{tbl}  id={row['id']}  {fmt_usd(b)}")
    return issues

# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────
def main():
    ts_start = datetime.now(timezone.utc)
    WIDTH = 72

    print(f"\n{C.BOLD}{C.CYAN}{'═' * WIDTH}")
    print(f"  🔱  OMEGA FINANCIAL CONSOLIDATION SCANNER  v3".center(WIDTH))
    print(f"  {ts_start.strftime('%Y-%m-%d  %H:%M:%S UTC')}".center(WIDTH))
    print(f"{'═' * WIDTH}{C.RESET}")

    grand_total = Decimal(0)
    all_data    = {}
    report      = {"generated_at": ts_start.isoformat(), "sources": {}}

    # ── FILESYSTEM ────────────────────────────────────────────────
    fs_result = scan_filesystem(FS_SCAN_ROOTS)
    if fs_result["total"] > 0:
        grand_total += fs_result["total"]
        all_data["filesystem"] = {
            "db_total": fs_result["total"],
            "tables": {
                f["source"]: {"row_count": 1, "total": f["value"],
                              "rows": [{"id": f["key"], "balance": f["value"]}]}
                for f in fs_result["findings"]
            }
        }
        report["sources"]["filesystem"] = {
            "total": str(fs_result["total"]),
            "roots": fs_result["roots_found"],
            "files_scanned": fs_result["files_scanned"],
        }

    # ── DATABASES ─────────────────────────────────────────────────
    seen_dbs = set()
    for cfg in DB_CONFIGS:
        db = cfg["dbname"]
        if db in seen_dbs:
            continue
        seen_dbs.add(db)
        targets = DB_SCAN_TARGETS.get(db, [])
        result  = scan_database(db, DB_CONFIGS, targets)
        if result is None:
            continue
        grand_total += result["db_total"]
        all_data[db] = result
        report["sources"][db] = {
            "total": str(result["db_total"]),
            "user":  result["user"],
            "tables": {
                tbl: {
                    "row_count": str(info["row_count"]),
                    "total":     str(info["total"]),
                    "auto":      info.get("auto", False),
                    "rows": [{"id": r["id"], "balance": str(r["balance"])} for r in info["rows"]],
                }
                for tbl, info in result["tables"].items()
            },
        }

    # ── SUMMARY TABLE ─────────────────────────────────────────────
    print(f"\n\n{C.BOLD}{C.CYAN}{'═' * WIDTH}")
    print(f"  🔱  CONSOLIDATED SUMMARY".center(WIDTH))
    print(f"{'═' * WIDTH}{C.RESET}")

    for source, data in all_data.items():
        label = source.upper()
        sub   = data["db_total"]
        pct   = (sub / grand_total * 100) if grand_total else Decimal(0)
        bar_w = int(pct / 2)
        bar   = f"{C.CYAN}{'█' * bar_w}{C.DIM}{'░' * (50 - bar_w)}{C.RESET}"
        print(f"\n  {C.BOLD}{C.WHITE}{label}{C.RESET}")
        print(f"  {bar}  {C.YELLOW}{pct:5.1f}%{C.RESET}")
        for tbl, info in data["tables"].items():
            tag = f"{C.DIM}[auto]{C.RESET} " if info.get("auto") else "       "
            print(f"    {tag}{tbl:<42} {fmt_amt(info['total'])}  ({info['row_count']} rows)")
        print(f"  {'─' * 68}")
        print(f"  {'Subtotal':<50} {fmt_amt(sub)}")

    print(f"\n{C.BOLD}{C.CYAN}{'═' * WIDTH}{C.RESET}")
    print(f"  {C.BOLD}{C.WHITE}{'GRAND TOTAL (ALL SOURCES)':<50}{C.RESET} {C.BOLD}{C.GOLD}{grand_total:>26,.6f}{C.RESET}")
    print(f"  {C.DIM}{'USD equivalent':<50} {fmt_usd(grand_total):>27}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}{'═' * WIDTH}{C.RESET}")

    # ── ANOMALIES ─────────────────────────────────────────────────
    print(f"\n{C.BOLD}🔎  Anomaly Check{C.RESET}")
    issues = check_anomalies(all_data)
    if issues:
        for i in issues:
            print(f"  {i}")
    else:
        print(f"  {C.GREEN}✓  No anomalies detected across all sources.{C.RESET}")

    # ── SAVE JSON ─────────────────────────────────────────────────
    report["grand_total"] = str(grand_total)
    ts_str = ts_start.strftime("%Y%m%d_%H%M%S")
    fname  = f"omega_consolidation_{ts_str}.json"
    with open(fname, "w") as f:
        json.dump(report, f, indent=2)

    elapsed = (datetime.now(timezone.utc) - ts_start).total_seconds()
    print(f"\n  {C.DIM}Scan completed in {elapsed:.2f}s  ·  Report saved → {fname}{C.RESET}\n")

if __name__ == "__main__":
    main()
