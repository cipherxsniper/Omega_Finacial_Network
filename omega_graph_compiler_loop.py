#!/usr/bin/env python3

import psycopg2
import json
import hashlib
from decimal import Decimal
from datetime import datetime, timezone

# ─────────────────────────────────────────────
# CAPITAL ANCHOR ENGINE (IMMUTABLE ROOT)
# ─────────────────────────────────────────────

CAPITAL_ANCHOR = Decimal("56000000000.00")
GENESIS_EVENT_TYPE = "GENESIS_MINT"

BANK_DB = "omega_bank"
LEDGER_DB = "omega_ledger"


# ─────────────────────────────────────────────
# SAFE SERIALIZER (ZERO-FAIL MODE)
# ─────────────────────────────────────────────

def sanitize(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize(i) for i in obj]
    return obj


# ─────────────────────────────────────────────
# HASH ENGINE
# ─────────────────────────────────────────────

def hash_graph(graph):
    safe = sanitize(graph)
    blob = json.dumps(safe, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()


# ─────────────────────────────────────────────
# DB QUERY CORE
# ─────────────────────────────────────────────

def query(db, sql):
    conn = psycopg2.connect(database=db)
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]


# ─────────────────────────────────────────────
# SCANNERS (INLINE, NO MODULES)
# ─────────────────────────────────────────────

def scan_bank():
    return query(BANK_DB, "SELECT * FROM accounts;")


def scan_ledger():
    return query(LEDGER_DB, "SELECT * FROM ledger_entries;")


def scan_fx():
    try:
        return query(LEDGER_DB, "SELECT * FROM fx_logs;")
    except Exception:
        return []


# ─────────────────────────────────────────────
# GRAPH BUILDERS (ALL VIEWS INLINE)
# ─────────────────────────────────────────────

def build_views():
    bank = scan_bank()
    ledger = scan_ledger()
    fx = scan_fx()

    return bank, ledger, fx


# ─────────────────────────────────────────────
# GENESIS DETECTOR
# ─────────────────────────────────────────────

def detect_genesis(ledger):
    genesis_events = []

    for e in ledger:
        if e.get("event_type") == GENESIS_EVENT_TYPE:
            genesis_events.append(e)

    return genesis_events


# ─────────────────────────────────────────────
# CAPITAL ANCHOR ENGINE
# ─────────────────────────────────────────────

def apply_capital_anchor(bank, ledger):
    genesis_events = detect_genesis(ledger)

    injected = Decimal("0")

    for g in genesis_events:
        injected += Decimal(str(g.get("amount", 0)))

    # deterministic override rule
    if injected == 0:
        injected = CAPITAL_ANCHOR

    return injected


# ─────────────────────────────────────────────
# GRAPH COMPILER LOOP
# ─────────────────────────────────────────────

def compile_graph():
    bank, ledger, fx = build_views()

    capital = apply_capital_anchor(bank, ledger)

    bank_net = sum([Decimal(str(b.get("balance", 0))) for b in bank])
    ledger_net = sum([
        Decimal(str(l.get("amount", 0))) if "amount" in l else Decimal("0")
        for l in ledger
    ])

    system_sum = bank_net + ledger_net

    correction = capital - system_sum

    graph = {
        "capital_anchor": str(capital),
        "bank_view": bank,
        "ledger_view": ledger,
        "fx_view": fx,
        "liquidity_view": {
            "bank_net": str(bank_net),
            "ledger_net": str(ledger_net),
            "system_sum": str(system_sum)
        },
        "reconciliation_view": {
            "correction": str(correction),
            "drift": str(abs(correction))
        },
        "genesis_events": detect_genesis(ledger),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    return graph


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    print("🔱 OMEGA GRAPH COMPILER LOOP (KERNEL MODE)\n")

    graph = compile_graph()
    h = hash_graph(graph)

    print("GRAPH HASH:", h)

    print("\n── BANK VIEW SAMPLE ──")
    for b in graph["bank_view"][:5]:
        print(b)

    print("\n── LEDGER VIEW SAMPLE ──")
    for l in graph["ledger_view"][:5]:
        print(l)

    print("\n✔ COMPILATION COMPLETE — KERNEL ACTIVE\n")


if __name__ == "__main__":
    main()

