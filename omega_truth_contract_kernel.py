# 🔱 OMEGA CANONICAL TRUTH CONTRACT v1 KERNEL
# Founder-Level Financial Operating Core

import json
import hashlib
from decimal import Decimal
from datetime import datetime
from collections import defaultdict
from liquidity_engine import attach_liquidity


# =========================================================
# 🧠 SAFE SERIALIZER (FIXES Decimal + datetime permanently)
# =========================================================
def safe(o):
    if isinstance(o, Decimal):
        return str(o)
    if isinstance(o, datetime):
        return o.isoformat()
    if isinstance(o, dict):
        return {k: safe(v) for k, v in o.items()}
    if isinstance(o, list):
        return [safe(v) for v in o]
    return o


# =========================================================
# 🔐 GRAPH HASH (CANONICAL)
# =========================================================
def hash_graph(graph):
    blob = json.dumps(safe(graph), sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()


# =========================================================
# 🧱 EVENT REDUCER (CORE TRUTH ENGINE)
# =========================================================
def apply_event(state, e):
    etype = e["event_type"]

    if etype == "GENESIS_MINT":
        # 🔱 CAPITAL ANCHOR (NO LIABILITY EFFECT)
        state["capital_anchor"] += Decimal(e["amount"])
        return state

    debit = e.get("debit_account")
    credit = e.get("credit_account")
    amt = Decimal(str(e["amount"]))

    state["accounts"].setdefault(debit, Decimal("0"))
    state["accounts"].setdefault(credit, Decimal("0"))

    state["accounts"][debit] -= amt
    state["accounts"][credit] += amt

    return state


# =========================================================
# 🔁 REPLAY ENGINE (EVENT SOURCING CORE)
# =========================================================
def replay(events):
    state = {
        "accounts": defaultdict(lambda: Decimal("0")),
        "capital_anchor": Decimal("0")
    }

    for e in sorted(events, key=lambda x: x["timestamp"]):
        state = apply_event(state, e)

    return state


# =========================================================
# 🧮 RECONCILIATION ENGINE (STRIPE-STYLE)
# =========================================================
def reconcile(wallets, projection):
    errors = []

    for w in wallets:
        wid = w["id"]
        actual = Decimal(str(w.get("balance", 0)))
        computed = projection.get(wid, Decimal("0"))

        if actual != computed:
            errors.append({
                "wallet": wid,
                "delta": str(computed - actual)
            })

    return errors


# =========================================================
# 📸 SNAPSHOT SEALER
# =========================================================
def seal_snapshot(graph):
    return {
        "hash": hash_graph(graph),
        "snapshot": safe(graph),
        "sealed": True,
        "timestamp": datetime.utcnow().isoformat()
    }


# =========================================================
# 🌉 TRUTH CONTRACT EXECUTION CORE
# =========================================================
def build_truth_graph(ledger_events, wallets):
    state = replay(ledger_events)

    wallet_projection = {}
    for w in wallets:
        wid = w["id"]
        wallet_projection[wid] = state["accounts"].get(wid, Decimal("0"))

    graph = {
        "accounts": state["accounts"],
        "capital_anchor": state["capital_anchor"],
        "wallet_projection": wallet_projection,
        "ledger_events": ledger_events
    }

    return graph


# =========================================================
# 🧠 CLI VIEW LAYER (NO SQL, ONLY DERIVED VIEWS)
# =========================================================
def cli_view(graph):
    print("\n🔱 OMEGA TRUTH CONTRACT VIEW\n")

    print("── ACCOUNTS ──")
    for k, v in list(graph["accounts"].items())[:10]:
        print(k, v)

    print("\n── CAPITAL ANCHOR ──")
    print(graph["capital_anchor"])

    print("\n── WALLET PROJECTION ──")
    for k, v in list(graph["wallet_projection"].items())[:10]:
        print(k, v)


# =========================================================
# 🚀 MAIN KERNEL ENTRYPOINT
# =========================================================
def main():
    print("🔱 OMEGA CANONICAL TRUTH CONTRACT v1")

    # MOCK INPUT HOOKS (replace with DB scanner layer)
    ledger_events = []
    wallets = []

    try:
        from truth_scanner import scan_ledger, scan_bank

        ledger_events = scan_ledger()
        wallets = scan_bank()

    except Exception as e:
        print("⚠️ Scanner fallback:", e)

    graph = build_truth_graph(ledger_events, wallets)

    cli_view(graph)

    snap = seal_snapshot(graph)

    print("\n📸 SNAPSHOT HASH:", snap["hash"])


if __name__ == "__main__":
    main()


# =========================================================
# 🌊 LIQUIDITY INTEGRATION LAYER (GRAPH EXTENSION)
# =========================================================
try:
    from omega_liquidity_engine import compute_liquidity

        liquidity = compute_liquidity(graph)
        graph["liquidity"] = liquidity
        return graph

except Exception as e:
    print("⚠️ Liquidity engine not loaded:", e)
