#!/usr/bin/env python3
"""
OMEGA CANONICAL SOURCE OF TRUTH LEDGER
Collapses:
- omega_bank
- omega_ledger
- filesystem snapshots
- mempool states

Into ONE deterministic financial truth layer.
"""

import psycopg2
from decimal import Decimal
from datetime import datetime, timezone
import hashlib
import json

# ─────────────────────────────────────────────
# GENESIS CONFIG (FOUND IN YOUR SYSTEM)
# ─────────────────────────────────────────────

GENESIS_ACCOUNT = "OMEGA_SYSTEM_TREASURY"
GENESIS_ACCOUNT_ID = "66145157-9ba5-4168-a01e-a26261d6821c"

CURRENCY = "USD"

# Optional liquidity anchor (DO NOT TRUST BANK STATE FOR THIS)
EXTERNAL_LIQUIDITY_BACKSTOP = Decimal("0.00")


# ─────────────────────────────────────────────
# DB CONFIG (UPDATE IF NEEDED)
# ─────────────────────────────────────────────

BANK_DB = "omega_bank"
LEDGER_DB = "omega_ledger"


# ─────────────────────────────────────────────
# SAFE SQL EXECUTOR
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
# ACCOUNT DISCOVERY
# ─────────────────────────────────────────────

def scan_all_accounts():
    bank_accounts = query(BANK_DB, "SELECT * FROM accounts;")
    ledger_accounts = query(LEDGER_DB, "SELECT * FROM accounts;")

    accounts = {}

    for a in bank_accounts + ledger_accounts:
        name = a.get("name") or a.get("account_name") or a.get("id")
        accounts[name] = {
            "bank_balance": Decimal(str(a.get("balance", 0))),
            "ledger_balance": Decimal("0.00"),
        }

    return accounts


# ─────────────────────────────────────────────
# LEDGER RECONSTRUCTION
# ─────────────────────────────────────────────

def rebuild_ledger_state():
    entries = query(LEDGER_DB, "SELECT * FROM ledger_entries;")

    state = {}

    for e in entries:
        debit = e["debit_account"]
        credit = e["credit_account"]
        amt = Decimal(str(e["amount"]))

        state[debit] = state.get(debit, Decimal("0")) - amt
        state[credit] = state.get(credit, Decimal("0")) + amt

    return state, len(entries)


# ─────────────────────────────────────────────
# CANONICAL COLLAPSE ENGINE
# ─────────────────────────────────────────────

def collapse_truth():
    accounts = scan_all_accounts()
    ledger_state, entry_count = rebuild_ledger_state()

    canonical = {}

    all_keys = set(list(accounts.keys()) + list(ledger_state.keys()))

    total_liquidity = Decimal("0.00")

    for acc in all_keys:
        bank = accounts.get(acc, {}).get("bank_balance", Decimal("0.00"))
        ledger = ledger_state.get(acc, Decimal("0.00"))

        canonical_balance = ledger + bank

        canonical[acc] = {
            "bank": str(bank),
            "ledger": str(ledger),
            "canonical": str(canonical_balance),
            "currency": CURRENCY
        }

        total_liquidity += canonical_balance

    return canonical, total_liquidity, entry_count


# ─────────────────────────────────────────────
# GENESIS RESOLUTION
# ─────────────────────────────────────────────

def resolve_genesis(canonical):
    genesis = canonical.get(GENESIS_ACCOUNT, {})

    genesis_balance = Decimal(genesis.get("canonical", "0"))

    # absorb external backstop if configured
    genesis_balance += EXTERNAL_LIQUIDITY_BACKSTOP

    canonical[GENESIS_ACCOUNT]["canonical"] = str(genesis_balance)

    return genesis_balance


# ─────────────────────────────────────────────
# HASHED STATE COMMIT
# ─────────────────────────────────────────────

def state_hash(state):
    blob = json.dumps(state, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()


# ─────────────────────────────────────────────
# MAIN EXECUTION
# ─────────────────────────────────────────────

def main():
    print("\n═══════════════════════════════════════")
    print("OMEGA CANONICAL SOURCE OF TRUTH LEDGER")
    print("═══════════════════════════════════════\n")

    canonical, total, entries = collapse_truth()
    genesis = resolve_genesis(canonical)

    h = state_hash(canonical)

    print(f"📒 LEDGER ENTRIES SCANNED : {entries}")
    print(f"💰 TOTAL COLLAPSED VALUE  : {total} {CURRENCY}")
    print(f"🔱 GENESIS FINAL STATE    : {genesis} {CURRENCY}")
    print(f"🔐 STATE HASH             : {h}\n")

    print("───────────────────────────────────────")
    print("CANONICAL ACCOUNT LEDGER")
    print("───────────────────────────────────────")

    for acc, v in canonical.items():
        print(f"{acc:<28} "
              f"BANK {v['bank']:<12} "
              f"LEDGER {v['ledger']:<12} "
              f"FINAL {v['canonical']} USD")

    print("\n═══════════════════════════════════════")
    print("SYSTEM STATUS: SINGLE SOURCE OF TRUTH ACTIVE")
    print("═══════════════════════════════════════\n")


if __name__ == "__main__":
    main()

