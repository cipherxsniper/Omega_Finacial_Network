
#!/usr/bin/env python3
"""
=============================================================
OMEGA BANK LIVE  —  bank_live.py
=============================================================
Unified production financial control plane.

Merges: accounts + wallets + ledger_entries
Computes:
  - Truth-based ledger balances (CREDIT - DEBIT per wallet)
  - Spendable liquidity (positive balances only)
  - Treasury / System / User account classification
  - Full global state snapshot

CLI output: aligned tables, sorted, production-quality.

Run:
  python bank_live.py
  python bank_live.py --ledger
  python bank_live.py --treasury
  python bank_live.py --liquidity
  python bank_live.py --snapshot
  python bank_live.py --all
=============================================================
"""

import os
import sys
import argparse
import logging
from datetime import datetime, timezone
from typing import Optional

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger("bank_live")
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.WARNING,          # suppress INFO in CLI mode
    handlers=[logging.StreamHandler(sys.stderr)],
)

# =============================================================
# DB CONNECTION  (raises on failure — NO silent fallback)
# =============================================================

DB_CONFIG = {
    "dbname":   os.getenv("OMEGA_DB_NAME", "omega_bank"),
    "user":     os.getenv("OMEGA_DB_USER", "postgres"),
    "password": os.getenv("OMEGA_DB_PASS", ""),
    "host":     os.getenv("OMEGA_DB_HOST", "127.0.0.1"),
    "port":     int(os.getenv("OMEGA_DB_PORT", "5432")),
}


def _db():
    """Open connection. Raises psycopg2.Error on failure."""
    return psycopg2.connect(**DB_CONFIG)


def _assert_db():
    """Hard check — aborts with clear message if DB is unreachable."""
    try:
        conn = _db()
        conn.close()
    except Exception as e:
        print(f"\n  FATAL: Cannot connect to database.\n  Host: {DB_CONFIG['host']}:{DB_CONFIG['port']}\n  DB  : {DB_CONFIG['dbname']}\n  Err : {e}\n", file=sys.stderr)
        sys.exit(1)


# =============================================================
# ACCOUNT CLASSIFICATION
# =============================================================

# Keyword rules for type inference when 'type' column is absent/null
_TREASURY_KEYWORDS  = {"treasury", "reserve", "float", "escrow", "holding", "master"}
_SYSTEM_KEYWORDS    = {"system", "fee", "internal", "ops", "settlement", "platform", "stripe"}
# Everything else → USER

def classify_account(account: dict) -> str:
    """
    Returns 'TREASURY' | 'SYSTEM' | 'USER' based on
    account type column first, then name keyword matching.
    """
    raw_type = str(account.get("type") or "").lower().strip()
    raw_name = str(account.get("name") or "").lower().strip()

    if raw_type in ("treasury",):
        return "TREASURY"
    if raw_type in ("system", "internal", "fee", "platform"):
        return "SYSTEM"
    if raw_type in ("user", "personal", "customer"):
        return "USER"

    # Fall back to name-based keyword scan
    for kw in _TREASURY_KEYWORDS:
        if kw in raw_name:
            return "TREASURY"
    for kw in _SYSTEM_KEYWORDS:
        if kw in raw_name:
            return "SYSTEM"

    return "USER"


# =============================================================
# CORE QUERIES  (all raise on DB error — no empty returns)
# =============================================================

def fetch_accounts() -> list[dict]:
    """
    Pull all accounts.
    Raises on error.
    """
    conn = _db()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT
                id,
                name,
                COALESCE(type, 'unknown')  AS type,
                created_at
            FROM accounts
            ORDER BY name ASC NULLS LAST
        """)
        rows = [dict(r) for r in cur.fetchall()]
        return rows
    finally:
        conn.close()


def fetch_wallet_balances() -> list[dict]:
    """
    Compute truth-based ledger balance per wallet.
    balance = SUM(CREDIT) - SUM(DEBIT)
    Raises on error.
    """
    conn = _db()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT
                wallet_id,
                COUNT(*)                                                        AS entry_count,
                SUM(CASE WHEN direction = 'CREDIT' THEN amount ELSE 0 END)     AS total_credits,
                SUM(CASE WHEN direction = 'DEBIT'  THEN amount ELSE 0 END)     AS total_debits,
                SUM(CASE WHEN direction = 'CREDIT' THEN amount ELSE 0 END)
              - SUM(CASE WHEN direction = 'DEBIT'  THEN amount ELSE 0 END)     AS balance,
                MAX(created_at)                                                 AS last_activity
            FROM ledger_entries
            GROUP BY wallet_id
            ORDER BY balance DESC
        """)
        rows = []
        for r in cur.fetchall():
            rows.append({
                "wallet_id":     r["wallet_id"],
                "entry_count":   int(r["entry_count"] or 0),
                "total_credits": float(r["total_credits"] or 0),
                "total_debits":  float(r["total_debits"]  or 0),
                "balance":       float(r["balance"]       or 0),
                "last_activity": r["last_activity"],
            })
        return rows
    finally:
        conn.close()


def fetch_ledger_entries(limit: int = 50, wallet_id: Optional[str] = None) -> list[dict]:
    """
    Fetch ledger entries, newest first.
    Raises on error.
    """
    conn = _db()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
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
        rows = []
        for r in cur.fetchall():
            rows.append({
                "id":         r["id"],
                "wallet_id":  r["wallet_id"],
                "direction":  r["direction"],
                "amount":     float(r["amount"] or 0),
                "created_at": r["created_at"],
            })
        return rows
    finally:
        conn.close()


def fetch_ledger_stats() -> dict:
    """Full ledger aggregate stats. Raises on error."""
    conn = _db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT
                COUNT(*)                                                    AS total_entries,
                COUNT(DISTINCT wallet_id)                                   AS unique_wallets,
                SUM(CASE WHEN direction='CREDIT' THEN amount ELSE 0 END)   AS gross_credits,
                SUM(CASE WHEN direction='DEBIT'  THEN amount ELSE 0 END)   AS gross_debits,
                SUM(CASE WHEN direction='CREDIT' THEN amount ELSE 0 END)
              - SUM(CASE WHEN direction='DEBIT'  THEN amount ELSE 0 END)   AS net_position,
                MIN(created_at)                                             AS first_entry,
                MAX(created_at)                                             AS last_entry
            FROM ledger_entries
        """)
        row = cur.fetchone()
        if not row:
            raise RuntimeError("ledger_entries returned no rows")
        return {
            "total_entries":   int(row[0]   or 0),
            "unique_wallets":  int(row[1]   or 0),
            "gross_credits":   float(row[2] or 0),
            "gross_debits":    float(row[3] or 0),
            "net_position":    float(row[4] or 0),
            "first_entry":     str(row[5])  if row[5] else "—",
            "last_entry":      str(row[6])  if row[6] else "—",
        }
    finally:
        conn.close()


# =============================================================
# MERGED UNIFIED VIEW
# =============================================================

def build_unified_view() -> dict:
    """
    Single call that merges accounts + wallets + ledger.

    Returns:
    {
      "accounts":  [{...account, classification, wallet_balance}],
      "wallets":   [{...wallet_balance}],
      "orphan_wallets": [wallets with no matching account],
      "ledger_stats": {...},
      "liquidity": {...},
      "treasury":  {...},
      "snapshot_time": "...",
    }
    """
    accounts = fetch_accounts()
    wallets  = fetch_wallet_balances()
    stats    = fetch_ledger_stats()

    # Index wallets by wallet_id for O(1) lookup
    wallet_index = {w["wallet_id"]: w for w in wallets}

    # Classify every account and attach its wallet balance
    for acc in accounts:
        acc["classification"] = classify_account(acc)
        wid = acc.get("id")   # assumes account.id == wallet_id; adjust if needed
        if wid and wid in wallet_index:
            acc["wallet_balance"] = wallet_index[wid]["balance"]
            acc["last_activity"]  = wallet_index[wid]["last_activity"]
            acc["entry_count"]    = wallet_index[wid]["entry_count"]
        else:
            acc["wallet_balance"] = None   # no ledger entries for this account
            acc["last_activity"]  = None
            acc["entry_count"]    = 0

    # Detect wallets with no matching account
    account_ids     = {a["id"] for a in accounts}
    orphan_wallets  = [w for w in wallets if w["wallet_id"] not in account_ids]

    # Liquidity: only wallets with positive balance
    positive_wallets = [w for w in wallets if w["balance"] > 0]
    spendable        = sum(w["balance"] for w in positive_wallets)
    locked           = sum(abs(w["balance"]) for w in wallets if w["balance"] < 0)

    liquidity = {
        "spendable_total":    spendable,
        "locked_total":       locked,
        "positive_wallets":   len(positive_wallets),
        "negative_wallets":   sum(1 for w in wallets if w["balance"] < 0),
        "zero_wallets":       sum(1 for w in wallets if w["balance"] == 0),
        "net_system_balance": stats["net_position"],
    }

    # Treasury classification totals
    treasury_accs = [a for a in accounts if a["classification"] == "TREASURY"]
    system_accs   = [a for a in accounts if a["classification"] == "SYSTEM"]
    user_accs     = [a for a in accounts if a["classification"] == "USER"]

    def _sum_balances(accs):
        return sum(a["wallet_balance"] for a in accs if a["wallet_balance"] is not None)

    treasury = {
        "treasury_accounts": len(treasury_accs),
        "system_accounts":   len(system_accs),
        "user_accounts":     len(user_accs),
        "treasury_balance":  _sum_balances(treasury_accs),
        "system_balance":    _sum_balances(system_accs),
        "user_balance":      _sum_balances(user_accs),
        "accounts":          treasury_accs,
    }

    return {
        "snapshot_time":  datetime.now(timezone.utc).isoformat(),
        "accounts":       accounts,
        "wallets":        wallets,
        "orphan_wallets": orphan_wallets,
        "ledger_stats":   stats,
        "liquidity":      liquidity,
        "treasury":       treasury,
    }


# =============================================================
# FORMATTED CLI OUTPUT
# =============================================================

W = 72   # total table width

def _hr(char="═"):
    return char * W

def _hdr(title: str) -> str:
    pad  = W - 2 - len(title)
    left = pad // 2
    rgt  = pad - left
    return f"╔{'═'*W}╗\n║{' '*left}{title}{' '*rgt}║\n╚{'═'*W}╝"

def _row(*cols, widths):
    parts = [str(c).ljust(w) for c, w in zip(cols, widths)]
    return "  " + "  ".join(parts)

def _amt(v) -> str:
    if v is None:
        return "—".rjust(14)
    return f"{float(v):>14,.2f}"

def _ts(v) -> str:
    if not v:
        return "—"
    return str(v)[:16]


def print_accounts(view: dict):
    accounts = sorted(view["accounts"], key=lambda a: a["classification"] + str(a.get("name") or ""))
    print(_hdr("OMEGA BANK — ACCOUNTS"))
    print()

    # Column widths: ID, Name, Type, Class, Balance, Last Activity
    W_ID   = 20
    W_NAME = 22
    W_TYPE = 10
    W_CLS  = 10
    W_BAL  = 16
    W_TS   = 16

    header = _row("ACCOUNT ID", "NAME", "TYPE", "CLASS", "BALANCE", "LAST ACTIVITY",
                   widths=[W_ID, W_NAME, W_TYPE, W_CLS, W_BAL, W_TS])
    print(header)
    print("  " + "─" * (W_ID + W_NAME + W_TYPE + W_CLS + W_BAL + W_TS + 10))

    current_cls = None
    for acc in accounts:
        cls = acc["classification"]
        if cls != current_cls:
            current_cls = cls
            label = {"TREASURY": "▸ TREASURY", "SYSTEM": "▸ SYSTEM", "USER": "▸ USER ACCOUNTS"}.get(cls, cls)
            print(f"\n  {label}")
        bal = _amt(acc["wallet_balance"]).strip()
        bal_str = bal.rjust(W_BAL)
        row = _row(
            str(acc.get("id",""))[:W_ID],
            str(acc.get("name","—"))[:W_NAME],
            str(acc.get("type","—"))[:W_TYPE],
            cls[:W_CLS],
            bal_str,
            _ts(acc.get("last_activity"))[:W_TS],
            widths=[W_ID, W_NAME, W_TYPE, W_CLS, W_BAL, W_TS],
        )
        print(row)

    print()
    orphans = view.get("orphan_wallets", [])
    if orphans:
        print(f"  ⚠  {len(orphans)} orphan wallet(s) (ledger entries but no account record):")
        for w in orphans[:5]:
            print(f"     {w['wallet_id']}  balance={w['balance']:,.2f}")
    print()


def print_ledger(entries: list[dict], stats: dict):
    print(_hdr("OMEGA BANK — LEDGER STREAM"))
    print()

    # Stats header
    print(f"  Total entries   : {stats['total_entries']:,}")
    print(f"  Unique wallets  : {stats['unique_wallets']:,}")
    print(f"  Gross credits   : {stats['gross_credits']:>16,.2f}")
    print(f"  Gross debits    : {stats['gross_debits']:>16,.2f}")
    net = stats['net_position']
    flag = " ⚠  NET NEGATIVE" if net < 0 else ""
    print(f"  Net position    : {net:>16,.2f}{flag}")
    print(f"  First entry     : {_ts(stats['first_entry'])}")
    print(f"  Last entry      : {_ts(stats['last_entry'])}")
    print()
    print("  " + "─" * 66)

    W_ID  = 10
    W_WID = 20
    W_DIR = 8
    W_AMT = 16
    W_TS  = 18
    hdr = _row("ENTRY ID", "WALLET", "DIR", "AMOUNT", "TIMESTAMP",
                widths=[W_ID, W_WID, W_DIR, W_AMT, W_TS])
    print(hdr)
    print("  " + "─" * 66)

    for e in entries:
        arrow = "▲ CR" if e["direction"] == "CREDIT" else "▼ DB"
        print(_row(
            str(e["id"])[:W_ID],
            str(e["wallet_id"])[:W_WID],
            arrow,
            f"{e['amount']:>14,.2f}",
            _ts(e["created_at"]),
            widths=[W_ID, W_WID, W_DIR, W_AMT, W_TS],
        ))
    print()


def print_treasury(view: dict):
    t = view["treasury"]
    print(_hdr("OMEGA BANK — TREASURY CLASSIFICATION"))
    print()

    cats = [
        ("TREASURY", t["treasury_accounts"], t["treasury_balance"]),
        ("SYSTEM",   t["system_accounts"],   t["system_balance"]),
        ("USER",     t["user_accounts"],      t["user_balance"]),
    ]
    total_bal = t["treasury_balance"] + t["system_balance"] + t["user_balance"]

    W_CLS  = 12
    W_CNT  = 10
    W_BAL  = 20
    W_PCT  = 10
    hdr = _row("CLASS", "ACCOUNTS", "TOTAL BALANCE", "SHARE %",
                widths=[W_CLS, W_CNT, W_BAL, W_PCT])
    print(hdr)
    print("  " + "─" * (W_CLS + W_CNT + W_BAL + W_PCT + 6))

    for cls, cnt, bal in cats:
        pct = (bal / total_bal * 100) if total_bal else 0
        print(_row(
            cls,
            str(cnt).rjust(W_CNT - 2),
            f"{bal:>18,.2f}",
            f"{pct:>8.1f}%",
            widths=[W_CLS, W_CNT, W_BAL, W_PCT],
        ))

    print("  " + "─" * (W_CLS + W_CNT + W_BAL + W_PCT + 6))
    print(_row("TOTAL", str(t["treasury_accounts"] + t["system_accounts"] + t["user_accounts"]).rjust(W_CNT - 2),
               f"{total_bal:>18,.2f}", "100.0%",
               widths=[W_CLS, W_CNT, W_BAL, W_PCT]))
    print()

    # Treasury account detail
    if t["accounts"]:
        print("  ▸ Treasury account detail:")
        for acc in t["accounts"]:
            bal = acc.get("wallet_balance")
            bal_str = f"{bal:,.2f}" if bal is not None else "no entries"
            print(f"    {str(acc.get('id','')):<20}  {str(acc.get('name','')):<22}  {bal_str:>14}")
    print()


def print_liquidity(view: dict):
    liq = view["liquidity"]
    stats = view["ledger_stats"]
    wallets = view["wallets"]

    print(_hdr("OMEGA BANK — LIQUIDITY ENGINE"))
    print()

    spendable = liq["spendable_total"]
    locked    = liq["locked_total"]
    net       = liq["net_system_balance"]

    print(f"  Spendable liquidity   : {spendable:>16,.2f}  (sum of positive balances)")
    print(f"  Locked / negative     : {locked:>16,.2f}  (sum of absolute negative balances)")
    print(f"  Net system position   : {net:>16,.2f}")
    print()
    print(f"  Positive wallets      : {liq['positive_wallets']:>6}")
    print(f"  Negative wallets      : {liq['negative_wallets']:>6}  {'⚠  OVERDRAFT DETECTED' if liq['negative_wallets'] else ''}")
    print(f"  Zero wallets          : {liq['zero_wallets']:>6}")
    print(f"  Total wallets tracked : {len(wallets):>6}")
    print()

    # Top 10 positive wallets
    pos = sorted([w for w in wallets if w["balance"] > 0], key=lambda x: x["balance"], reverse=True)
    if pos:
        print("  ▸ Top liquidity pools:")
        W_WID = 22
        W_BAL = 16
        W_CNT = 8
        W_TS  = 16
        print(_row("WALLET", "BALANCE", "ENTRIES", "LAST ACTIVITY",
                    widths=[W_WID, W_BAL, W_CNT, W_TS]))
        print("  " + "─" * (W_WID + W_BAL + W_CNT + W_TS + 6))
        for w in pos[:10]:
            print(_row(
                str(w["wallet_id"])[:W_WID],
                f"{w['balance']:>14,.2f}",
                str(w["entry_count"]).rjust(W_CNT - 2),
                _ts(w["last_activity"]),
                widths=[W_WID, W_BAL, W_CNT, W_TS],
            ))

    # Negative / overdraft wallets
    neg = [w for w in wallets if w["balance"] < 0]
    if neg:
        print()
        print("  ⚠  Overdraft wallets:")
        for w in neg:
            print(f"    {str(w['wallet_id']):<24}  {w['balance']:>14,.2f}  entries={w['entry_count']}")
    print()


def print_snapshot(view: dict):
    """Full consolidated snapshot — one-screen CEO view."""
    stats = view["ledger_stats"]
    liq   = view["liquidity"]
    t     = view["treasury"]
    ts    = view["snapshot_time"][:19].replace("T", " ")

    print(_hdr(f"OMEGA BANK — LIVE SNAPSHOT  {ts} UTC"))
    print()

    print(f"  ┌─ LEDGER ─────────────────────────────────────────────┐")
    print(f"  │  Entries         : {stats['total_entries']:>10,}                      │")
    print(f"  │  Unique wallets  : {stats['unique_wallets']:>10,}                      │")
    print(f"  │  Gross credits   : {stats['gross_credits']:>16,.2f}                │")
    print(f"  │  Gross debits    : {stats['gross_debits']:>16,.2f}                │")
    net = stats['net_position']
    net_flag = " ⚠" if net < 0 else "  "
    print(f"  │  Net position    : {net:>16,.2f}  {net_flag}             │")
    print(f"  └──────────────────────────────────────────────────────┘")
    print()

    print(f"  ┌─ LIQUIDITY ───────────────────────────────────────────┐")
    print(f"  │  Spendable       : {liq['spendable_total']:>16,.2f}                │")
    print(f"  │  Locked/Negative : {liq['locked_total']:>16,.2f}                │")
    print(f"  │  Positive wlts   : {liq['positive_wallets']:>10,}                      │")
    neg_flag = " ⚠" if liq['negative_wallets'] else "  "
    print(f"  │  Negative wlts   : {liq['negative_wallets']:>10,}  {neg_flag}                  │")
    print(f"  └──────────────────────────────────────────────────────┘")
    print()

    print(f"  ┌─ TREASURY ────────────────────────────────────────────┐")
    print(f"  │  Treasury accts  : {t['treasury_accounts']:>10,}  bal={t['treasury_balance']:>14,.2f}  │")
    print(f"  │  System accts    : {t['system_accounts']:>10,}  bal={t['system_balance']:>14,.2f}  │")
    print(f"  │  User accts      : {t['user_accounts']:>10,}  bal={t['user_balance']:>14,.2f}  │")
    print(f"  └──────────────────────────────────────────────────────┘")
    print()

    if view.get("orphan_wallets"):
        print(f"  ⚠  {len(view['orphan_wallets'])} orphan wallet(s) detected (wallets with no account record)")
        print()


# =============================================================
# PUBLIC API  (imported by router and Telegram bot)
# =============================================================

def get_live_snapshot() -> dict:
    """
    Full unified snapshot — deterministic, no mocks.
    Raises on DB error.
    """
    return build_unified_view()


def get_liquidity() -> dict:
    """Return liquidity block from live snapshot."""
    return build_unified_view()["liquidity"]


def get_treasury() -> dict:
    """Return treasury classification block from live snapshot."""
    return build_unified_view()["treasury"]


def get_ledger_view(limit: int = 50) -> tuple[list[dict], dict]:
    """Return (entries, stats) tuple. Raises on DB error."""
    entries = fetch_ledger_entries(limit=limit)
    stats   = fetch_ledger_stats()
    return entries, stats


# =============================================================
# CLI ENTRYPOINT
# =============================================================

def main():
    parser = argparse.ArgumentParser(
        prog="bank_live",
        description="Omega Bank — Live Financial Control Plane",
    )
    parser.add_argument("--accounts",  action="store_true", help="Show account table")
    parser.add_argument("--ledger",    action="store_true", help="Show ledger stream")
    parser.add_argument("--treasury",  action="store_true", help="Show treasury classification")
    parser.add_argument("--liquidity", action="store_true", help="Show liquidity engine")
    parser.add_argument("--snapshot",  action="store_true", help="Show full snapshot (default)")
    parser.add_argument("--all",       action="store_true", help="Show all views")
    parser.add_argument("--limit",     type=int, default=30, help="Ledger entry limit (default 30)")
    args = parser.parse_args()

    # Default: show snapshot
    show_all = args.all
    show_snap = args.snapshot or not any([
        args.accounts, args.ledger, args.treasury, args.liquidity, args.all
    ])

    _assert_db()

    view = build_unified_view()

    if show_all or args.accounts:
        print_accounts(view)

    if show_all or args.ledger:
        entries, stats = get_ledger_view(limit=args.limit)
        print_ledger(entries, stats)

    if show_all or args.treasury:
        print_treasury(view)

    if show_all or args.liquidity:
        print_liquidity(view)

    if show_all or show_snap:
        print_snapshot(view)


if __name__ == "__main__":
    main()

