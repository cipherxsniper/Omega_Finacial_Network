#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║        OMEGA FINANCIAL CONSOLIDATION SCANNER  v4               ║
║        SINGLE SOURCE OF TRUTH — ledger_postings only           ║
╚══════════════════════════════════════════════════════════════════╝

RULE: Only ledger_postings defines money.
      Events, snapshots, reports, and JSON files are metadata.
"""

import psycopg2
import json
from decimal import Decimal
from datetime import datetime, timezone

# ─────────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────────
DB_CONFIGS = [
    {"dbname": "omega_bank",   "user": "omega",   "host": "localhost"},
    {"dbname": "omega_bank",   "user": "u0_a253", "host": "localhost"},
    {"dbname": "omega_ledger", "user": "omega",   "host": "localhost"},
    {"dbname": "omega_ledger", "user": "u0_a253", "host": "localhost"},
]

# ── CANONICAL MONEY TABLES ────────────────────────────────────────
# These are the ONLY tables that define real balance state.
# Ordered by authority tier.
CANONICAL = {
    "omega_bank": [
        # Tier 1 — source of truth
        {"table": "ledger_postings",    "id": "posting_id",     "bal": "amount",
         "tier": 1, "label": "Core Ledger (postings)"},
        # Tier 2 — account state derived from postings
        {"table": "accounts",           "id": "account_id",     "bal": "balance",
         "tier": 2, "label": "Account Balances"},
        {"table": "wallets",            "id": "wallet_id",      "bal": "balance",
         "tier": 2, "label": "Wallet Balances"},
        # Tier 3 — collateral / reserve layer
        {"table": "reserve_segments",   "id": "segment_id",     "bal": "amount",
         "tier": 3, "label": "Reserve Segments"},
        {"table": "treasury_reserve",   "id": "account_id",     "bal": "balance",
         "tier": 3, "label": "Treasury Reserve"},
        {"table": "currency_treasury",  "id": "treasury_id",    "bal": "balance",
         "tier": 3, "label": "Currency Treasury"},
        # Tier 4 — in-flight / settlement layer
        {"table": "transactions",       "id": "transaction_id", "bal": "amount",
         "tier": 4, "label": "Transactions (in-flight)"},
        {"table": "ledger_entries",     "id": "entry_id",       "bal": "amount",
         "tier": 4, "label": "Ledger Entries"},
        {"table": "pending_holds",      "id": "hold_id",        "bal": "amount",
         "tier": 4, "label": "Pending Holds"},
        {"table": "authorization_holds","id": "hold_id",        "bal": "amount",
         "tier": 4, "label": "Auth Holds"},
        {"table": "payment_settlements","id": "settlement_id",  "bal": "amount",
         "tier": 4, "label": "Settlements"},
    ],
    "omega_ledger": [
        {"table": "ledger_postings",    "id": "posting_id",     "bal": "amount",
         "tier": 1, "label": "Core Ledger (postings)"},
        {"table": "accounts",           "id": "account_id",     "bal": "balance",
         "tier": 2, "label": "Account Balances"},
        {"table": "ledger_entries",     "id": "entry_id",       "bal": "amount",
         "tier": 4, "label": "Ledger Entries"},
    ],
}

# ── EXPLICITLY EXCLUDED (metadata / derivatives) ──────────────────
EXCLUDED_REASON = {
    "omega_events":       "event log — not a balance",
    "transaction_stream": "stream log — not a balance",
    "audit_logs":         "audit metadata",
    "connector_event_log":"event metadata",
    "consensus_drift_log":"reconciliation metadata",
    "invariant_failures": "error log",
    "omega_idempotency_log": "idempotency metadata",
    "system_snapshots":   "snapshot — derived",
    "reconciliation_snapshots": "snapshot — derived",
    "fraud_velocity_state": "fraud metadata",
    "velocity_tracking":  "fraud metadata",
}

# ─────────────────────────────────────────────────────────────────
#  COLOURS
# ─────────────────────────────────────────────────────────────────
class C:
    R  = "\033[0m"
    B  = "\033[1m"
    D  = "\033[2m"
    CY = "\033[96m"
    GR = "\033[92m"
    YL = "\033[93m"
    RD = "\033[91m"
    BL = "\033[94m"
    WH = "\033[97m"
    GD = "\033[33m"

W = 72

def rule(char="═"): print(f"{C.CY}{char * W}{C.R}")
def thin():         print(f"{C.D}{'─' * W}{C.R}")
def hdr(t):         print(f"\n{C.B}{C.CY}{t}{C.R}")
def ok(t):          print(f"  {C.GR}✓{C.R}  {t}")
def warn(t):        print(f"  {C.YL}⚠{C.R}   {t}")
def bad(t):         print(f"  {C.RD}✗{C.R}  {t}")
def note(t):        print(f"  {C.D}{t}{C.R}")

def amt(d, width=24):
    return f"{C.GD}{d:>{width},.2f}{C.R}"

def tier_label(t):
    labels = {1: f"{C.RD}T1{C.R}", 2: f"{C.YL}T2{C.R}",
              3: f"{C.BL}T3{C.R}", 4: f"{C.D}T4{C.R}"}
    return labels.get(t, "  ")

# ─────────────────────────────────────────────────────────────────
#  DB HELPERS
# ─────────────────────────────────────────────────────────────────
def connect(cfg):
    try:
        return psycopg2.connect(connect_timeout=4, **cfg)
    except psycopg2.OperationalError:
        return None

def cols(cur, tbl):
    cur.execute("SELECT column_name FROM information_schema.columns "
                "WHERE table_schema='public' AND table_name=%s", (tbl,))
    return {r[0] for r in cur.fetchall()}

def tbl_exists(cur, tbl):
    cur.execute("SELECT 1 FROM information_schema.tables "
                "WHERE table_schema='public' AND table_name=%s", (tbl,))
    return bool(cur.fetchone())

def first_col(cur, tbl):
    cur.execute("SELECT column_name FROM information_schema.columns "
                "WHERE table_schema='public' AND table_name=%s "
                "ORDER BY ordinal_position LIMIT 1", (tbl,))
    r = cur.fetchone()
    return r[0] if r else None

def fetch_rows(cur, tbl, id_col, bal_col):
    if not tbl_exists(cur, tbl):
        return []
    c = cols(cur, tbl)
    if id_col not in c:
        id_col = first_col(cur, tbl)
    if not id_col or bal_col not in c:
        return []
    try:
        cur.execute(
            f'SELECT "{id_col}", "{bal_col}" FROM "{tbl}" '
            f'WHERE "{bal_col}" IS NOT NULL '
            f'AND CAST("{bal_col}" AS NUMERIC) != 0'
        )
        return [{"id": str(r[0]), "bal": Decimal(str(r[1]))} for r in cur.fetchall()]
    except Exception as e:
        warn(f"{tbl}: {e}")
        return []

def double_entry_check(cur):
    """Net check on ledger_postings — must be near zero if balanced."""
    if not tbl_exists(cur, "ledger_postings"):
        return None
    c = cols(cur, "ledger_postings")
    if "entry_type" not in c or "amount" not in c:
        return None
    try:
        cur.execute("""
            SELECT
                COUNT(*)                                                         AS rows,
                SUM(amount)                                                      AS gross,
                SUM(CASE WHEN entry_type='debit'  THEN amount ELSE 0 END)       AS debits,
                SUM(CASE WHEN entry_type='credit' THEN amount ELSE 0 END)       AS credits,
                SUM(CASE WHEN entry_type='debit'  THEN amount ELSE -amount END) AS net
            FROM ledger_postings
        """)
        r = cur.fetchone()
        return {k: Decimal(str(v)) if v is not None else Decimal(0)
                for k, v in zip(["rows","gross","debits","credits","net"], r)}
    except Exception:
        return None

def account_map(cur):
    """Resolve wallet_id → account_id → net balance from postings."""
    if not tbl_exists(cur, "ledger_postings") or not tbl_exists(cur, "accounts"):
        return []
    c_post = cols(cur, "ledger_postings")
    if "account_id" not in c_post or "amount" not in c_post:
        return []
    try:
        cur.execute("""
            SELECT
                lp.account_id,
                a.balance                                                              AS stated_balance,
                SUM(CASE WHEN lp.entry_type='debit'  THEN lp.amount ELSE 0 END)       AS posting_debits,
                SUM(CASE WHEN lp.entry_type='credit' THEN lp.amount ELSE 0 END)       AS posting_credits,
                SUM(CASE WHEN lp.entry_type='debit'  THEN lp.amount ELSE -lp.amount END) AS posting_net
            FROM ledger_postings lp
            LEFT JOIN accounts a ON a.account_id = lp.account_id
            GROUP BY lp.account_id, a.balance
            ORDER BY posting_net DESC
        """)
        rows = cur.fetchall()
        return [
            {
                "account_id":     str(r[0]),
                "stated_balance": Decimal(str(r[1])) if r[1] else Decimal(0),
                "debits":         Decimal(str(r[2])),
                "credits":        Decimal(str(r[3])),
                "net":            Decimal(str(r[4])),
                "drift":          Decimal(str(r[1] or 0)) - Decimal(str(r[4])),
            }
            for r in rows
        ]
    except Exception:
        return []

# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────
def main():
    ts = datetime.now(timezone.utc)

    rule()
    print(f"{C.B}{C.CY}  🔱  OMEGA FINANCIAL CONSOLIDATION SCANNER  v4{C.R}".center(W + 20))
    print(f"{C.D}  SINGLE SOURCE OF TRUTH  ·  ledger_postings canonical{C.R}".center(W + 10))
    print(f"{C.D}  {ts.strftime('%Y-%m-%d  %H:%M:%S UTC')}{C.R}".center(W + 6))
    rule()

    report    = {"generated_at": ts.isoformat(), "databases": {}}
    grand     = Decimal(0)
    tier1_net = Decimal(0)   # only T1 canonical postings

    seen_dbs  = set()
    all_db_results = {}

    for cfg in DB_CONFIGS:
        db = cfg["dbname"]
        if db in seen_dbs:
            continue

        conn = connect(cfg)
        if conn is None:
            continue
        seen_dbs.add(db)

        hdr(f"━━  DATABASE: {db}  (as {cfg['user']})")
        cur = conn.cursor()

        db_result  = {"tiers": {1: [], 2: [], 3: [], 4: []}, "db_total": Decimal(0)}
        db_total   = Decimal(0)

        # ── Canonical scan ────────────────────────────────────────
        prev_tier = 0
        for entry in CANONICAL.get(db, []):
            tbl, id_col, bal_col = entry["table"], entry["id"], entry["bal"]
            tier, label          = entry["tier"], entry["label"]

            if tier != prev_tier:
                tier_names = {
                    1: "TIER 1 — SOURCE OF TRUTH",
                    2: "TIER 2 — ACCOUNT STATE",
                    3: "TIER 3 — COLLATERAL / RESERVE",
                    4: "TIER 4 — IN-FLIGHT / SETTLEMENT",
                }
                print(f"\n  {C.B}{tier_names[tier]}{C.R}")
                prev_tier = tier

            rows = fetch_rows(cur, tbl, id_col, bal_col)
            if not rows:
                note(f"  {tbl:<36} (empty / not found)")
                continue

            total = sum(r["bal"] for r in rows)
            db_total  += total
            db_result["tiers"][tier].append({
                "table": tbl, "label": label,
                "rows": len(rows), "total": total,
            })

            colour = C.RD if tier == 1 else (C.YL if tier == 2 else C.BL if tier == 3 else C.D)
            print(f"  {tier_label(tier)}  {colour}{label:<34}{C.R} "
                  f"rows={len(rows):>5}  {amt(total)}")

            if tier == 1 and db == "omega_bank":
                tier1_net += total

        # ── Double-entry integrity check ──────────────────────────
        de = double_entry_check(cur)
        if de:
            balanced = abs(de["net"]) < Decimal("0.01")
            col = C.GR if balanced else C.RD
            print(f"\n  {C.B}Ledger Double-Entry Integrity{C.R}")
            thin()
            print(f"  {'Gross sum':<30} {amt(de['gross'])}")
            print(f"  {'Debits':<30} {amt(de['debits'])}")
            print(f"  {'Credits':<30} {amt(de['credits'])}")
            print(f"  {'Net (debits − credits)':<30} {col}{de['net']:>24,.2f}{C.R}  "
                  f"{'✓ BALANCED' if balanced else '⚠ IMBALANCE — investigate'}")

        # ── Account mapping (T1 → T2 drift) ──────────────────────
        amap = account_map(cur)
        if amap:
            print(f"\n  {C.B}Account → Posting Reconciliation{C.R}")
            thin()
            print(f"  {'Account ID':<38} {'Stated':>14} {'Posting Net':>14} {'Drift':>12}")
            thin()
            drifters = 0
            for a in amap:
                drift_col = C.RD if abs(a["drift"]) > Decimal("0.01") else C.GR
                if abs(a["drift"]) > Decimal("0.01"):
                    drifters += 1
                print(f"  {a['account_id']:<38} "
                      f"{a['stated_balance']:>14,.2f} "
                      f"{a['net']:>14,.2f} "
                      f"{drift_col}{a['drift']:>12,.2f}{C.R}")
            thin()
            if drifters:
                warn(f"{drifters} account(s) have drift between stated balance and posting net")
            else:
                ok("All accounts reconcile to posting net")

        cur.close()
        conn.close()

        db_result["db_total"] = db_total
        grand += db_total
        all_db_results[db] = db_result
        report["databases"][db] = {
            "db_total": str(db_total),
            "tiers": {
                str(t): [
                    {"table": e["table"], "label": e["label"],
                     "rows": e["rows"], "total": str(e["total"])}
                    for e in entries
                ]
                for t, entries in db_result["tiers"].items()
            }
        }
        thin()
        print(f"  {C.B}{'Database subtotal':<44}{C.R} {amt(db_total)}")

    # ── FINAL SUMMARY ─────────────────────────────────────────────
    print(f"\n\n")
    rule()
    print(f"{C.B}{C.CY}  🔱  CANONICAL BALANCE SUMMARY{C.R}".center(W + 20))
    rule()

    print(f"\n  {C.D}Tier legend: "
          f"{C.RD}T1=Postings{C.R}  "
          f"{C.YL}T2=Accounts{C.R}  "
          f"{C.BL}T3=Reserves{C.R}  "
          f"{C.D}T4=In-flight{C.R}")
    thin()
    print(f"\n  {'Source':<20} {'Tier 1 (truth)':>20} {'All tiers':>20}")
    thin()

    for db, data in all_db_results.items():
        t1 = sum(e["total"] for e in data["tiers"][1])
        print(f"  {db:<20} {C.RD}{t1:>20,.2f}{C.R} {data['db_total']:>20,.2f}")

    rule()
    print(f"  {C.B}{'CANONICAL TOTAL (T1)':<30}{C.R} "
          f"{C.B}{C.RD}{tier1_net:>20,.2f}{C.R}  ← ledger_postings only")
    print(f"  {C.B}{'GROSS TOTAL (all tiers)':<30}{C.R} "
          f"{C.GD}{grand:>20,.2f}{C.R}  ← includes reserves + in-flight")
    rule()

    print(f"\n  {C.D}NOTE: Filesystem JSON files excluded entirely.")
    print(f"  JSON snapshots, event logs, and report files are metadata —")
    print(f"  they do not represent spendable balances.{C.R}\n")

    # ── ANOMALIES ─────────────────────────────────────────────────
    print(f"{C.B}🔎  Anomaly Check{C.R}")
    thin()
    issues = []
    for db, data in all_db_results.items():
        for tier_entries in data["tiers"].values():
            for e in tier_entries:
                if e["total"] < 0:
                    issues.append(f"{C.RD}NEGATIVE{C.R}  {db}.{e['table']}  {e['total']:,.2f}")
    if issues:
        for i in issues:
            print(f"  {i}")
    else:
        ok(f"No negative balances detected across canonical tables.")

    # ── SAVE ──────────────────────────────────────────────────────
    report["canonical_total_t1"] = str(tier1_net)
    report["grand_total_all_tiers"] = str(grand)
    fname = f"omega_consolidation_{ts.strftime('%Y%m%d_%H%M%S')}.json"
    with open(fname, "w") as f:
        json.dump(report, f, indent=2)

    elapsed = (datetime.now(timezone.utc) - ts).total_seconds()
    thin()
    print(f"  {C.D}Completed in {elapsed:.2f}s  ·  Saved → {fname}{C.R}\n")

if __name__ == "__main__":
    main()
