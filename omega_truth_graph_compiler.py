#!/usr/bin/env python3
"""
OMEGA TRUTH GRAPH COMPILER (FIXED)
- Adds deterministic JSON-safe hashing
- Enforces Claude-style serialization boundary
"""

import os
import psycopg2
import hashlib
import json
from decimal import Decimal
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

CAPITAL_ANCHOR = Decimal("56000000000.00")

BANK_DB = "omega_bank"
LEDGER_DB = "omega_ledger"

ROOT_SCAN_PATH = "/data/data/com.termux/files/home/Omega-Production/omega_bank"

# ─────────────────────────────────────────────
# DB LAYER
# ─────────────────────────────────────────────

def query(db, sql):
    conn = psycopg2.connect(database=db)
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [desc[0] for desc in cur.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]

# ─────────────────────────────────────────────
# STATE SANITIZER (CLAUDE FIX)
# ─────────────────────────────────────────────

def sanitize_for_graph(obj):
    if isinstance(obj, Decimal):
        return str(obj)

    if isinstance(obj, dict):
        return {k: sanitize_for_graph(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [sanitize_for_graph(i) for i in obj]

    return obj

# ─────────────────────────────────────────────
# HASH FUNCTION (FIXED)
# ─────────────────────────────────────────────

def hash_graph(graph):
    safe_graph = sanitize_for_graph(graph)
    blob = json.dumps(safe_graph, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()

# ─────────────────────────────────────────────
# SCANNERS
# ─────────────────────────────────────────────

def build_bank_view():
    rows = query(BANK_DB, "SELECT * FROM accounts;")
    bank = {}

    for r in rows:
        acc = r.get("name") or r.get("account_name") or r.get("id")
        bank[acc] = Decimal(str(r.get("balance", 0)))

    return bank


def build_ledger_view():
    rows = query(LEDGER_DB, "SELECT * FROM ledger_entries;")

    ledger = defaultdict(lambda: Decimal("0"))

    for r in rows:
        d = r["debit_account"]
        c = r["credit_account"]
        amt = Decimal(str(r["amount"]))

        ledger[d] -= amt
        ledger[c] += amt

    return dict(ledger)

# ─────────────────────────────────────────────
# LIQUIDITY VIEW
# ─────────────────────────────────────────────

def build_liquidity_view(bank, ledger):
    return {
        "bank_total": sum(bank.values()),
        "ledger_total": sum(ledger.values()),
        "derived_liquidity": sum(bank.values()) + sum(ledger.values())
    }

# ─────────────────────────────────────────────
# DRIFT ENGINE
# ─────────────────────────────────────────────

def compute_drift(bank, ledger):
    drift = []
    keys = set(bank.keys()) | set(ledger.keys())

    for k in keys:
        b = bank.get(k, Decimal("0"))
        l = ledger.get(k, Decimal("0"))

        if b != l:
            drift.append({
                "account": k,
                "bank": str(b),
                "ledger": str(l),
                "delta": str(b - l)
            })

    return drift

# ─────────────────────────────────────────────
# COMPILER
# ─────────────────────────────────────────────

def compile_graph():
    bank = build_bank_view()
    ledger = build_ledger_view()

    liquidity = build_liquidity_view(bank, ledger)
    drift = compute_drift(bank, ledger)

    system_sum = sum(bank.values()) + sum(ledger.values())
    correction = CAPITAL_ANCHOR - system_sum

    graph = {
        "capital_anchor": str(CAPITAL_ANCHOR),
        "bank_view": {k: str(v) for k, v in bank.items()},
        "ledger_view": {k: str(v) for k, v in ledger.items()},
        "liquidity_view": liquidity,
        "drift_view": drift,
        "system_sum": str(system_sum),
        "correction": str(correction),
    }

    return graph

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    print("\n🔱 OMEGA TRUTH GRAPH COMPILER (FIXED)\n")

    graph = compile_graph()
    h = hash_graph(graph)

    print("CAPITAL:", graph["capital_anchor"])
    print("SYSTEM:", graph["system_sum"])
    print("CORRECTION:", graph["correction"])
    print("DRIFT COUNT:", len(graph["drift_view"]))
    print("GRAPH HASH:", h)

    print("\n✔ COMPILATION COMPLETE — DETERMINISTIC STATE GRAPH ACTIVE\n")

if __name__ == "__main__":
    main()

