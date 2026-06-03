# =========================================================
# 🔱 OMEGA UNIFIED RECONCILIATION KERNEL v2
# Founder-Grade Financial Operating System Core
# =========================================================

from decimal import Decimal, InvalidOperation
from collections import defaultdict
import hashlib
import json
from datetime import datetime


# =========================================================
# 🧠 SAFE SERIALIZER (AUDIT SAFE)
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
# 🔐 GRAPH HASH (DETERMINISTIC AUDIT SEAL)
# =========================================================
def hash_graph(graph):
    blob = json.dumps(safe(graph), sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()


# =========================================================
# 🧱 EVENT REPLAY ENGINE (TRUTH SOURCE)
# =========================================================
def replay(events):
    state = {
        "accounts": defaultdict(lambda: Decimal("0")),
        "capital_anchor": Decimal("0")
    }

    for e in sorted(events, key=lambda x: x.get("timestamp", "")):
        etype = e.get("event_type")

        # ---------------- GENESIS ----------------
        if etype == "GENESIS_MINT":
            amount = Decimal(str(e.get("amount", "0")))
            state["capital_anchor"] += amount
            continue

        # ---------------- NORMAL EVENTS ----------------
        debit = e.get("debit_account")
        credit = e.get("credit_account")

        try:
            amt = Decimal(str(e.get("amount", "0")))
        except InvalidOperation:
            amt = Decimal("0")

        if debit:
            state["accounts"][debit] -= amt
        if credit:
            state["accounts"][credit] += amt

    return state


# =========================================================
# 🌊 LIQUIDITY ENGINE (DERIVED VIEW)
# =========================================================
def compute_liquidity(graph):
    net = Decimal("0")

    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))
    exposure = defaultdict(lambda: Decimal("0"))

    accounts = graph.get("accounts") or {}
    currency_map = graph.get("currency_map") or {}

    for acc, bal in accounts.items():
        try:
            bal = Decimal(str(bal))
        except:
            bal = Decimal("0")

        by_account[acc] += bal
        net += bal
        exposure[acc] += abs(bal)

        currency = currency_map.get(acc, "USD")
        by_currency[currency] += bal

    reserve_ratio = None
    liabilities = graph.get("total_liabilities")

    try:
        if liabilities:
            liabilities = Decimal(str(liabilities))
            if liabilities != 0:
                reserve_ratio = net / liabilities
    except:
        reserve_ratio = None

    return {
        "total_system_liquidity": net,
        "net_by_account": dict(by_account),
        "net_by_currency": dict(by_currency),
        "net_exposure_by_account": dict(exposure),
        "reserve_ratio": reserve_ratio,
    }


# =========================================================
# ⚖️ RECONCILIATION ENGINE (STRIPE-CLASS CORE)
# =========================================================
def reconcile(wallets, projection):
    errors = []

    for w in wallets:
        wid = w["id"]

        actual = Decimal(str(w.get("balance", "0")))
        computed = projection.get(wid, Decimal("0"))

        if actual != computed:
            errors.append({
                "wallet": wid,
                "delta": str(computed - actual)
            })

    return errors


# =========================================================
# 📸 SNAPSHOT SEALING (AUDIT FINALITY)
# =========================================================
def seal_snapshot(graph):
    return {
        "hash": hash_graph(graph),
        "snapshot": safe(graph),
        "sealed": True,
        "timestamp": datetime.utcnow().isoformat()
    }


# =========================================================
# 🌉 UNIFIED GRAPH BUILDER (SINGLE TRUTH CONTRACT)
# =========================================================
def build_graph(events, wallets):
    replay_state = replay(events)

    wallet_projection = {}

    for w in wallets:
        wid = w["id"]
        wallet_projection[wid] = replay_state["accounts"].get(wid, Decimal("0"))

    graph = {
        "accounts": replay_state["accounts"],
        "capital_anchor": replay_state["capital_anchor"],
        "wallet_projection": wallet_projection,
        "ledger_events": events,
        "wallets": wallets
    }

    # attach liquidity (DERIVED LAYER)
    graph["liquidity"] = compute_liquidity(graph)

    return graph


# =========================================================
# 🧠 CLI VIEW LAYER (NO SQL, NO MUTATION)
# =========================================================
def cli_view(graph):
    print("\n🔱 OMEGA UNIFIED RECONCILIATION KERNEL v2\n")

    print("── ACCOUNTS ──")
    for k, v in list(graph["accounts"].items())[:10]:
        print(k, v)

    print("\n── CAPITAL ANCHOR ──")
    print(graph["capital_anchor"])

    print("\n── LIQUIDITY ──")
    print(graph["liquidity"]["total_system_liquidity"])

    print("\n── WALLET PROJECTION ──")
    for k, v in list(graph["wallet_projection"].items())[:10]:
        print(k, v)


# =========================================================
# 🚀 MAIN EXECUTION KERNEL
# =========================================================
def main():
    print("🔱 OMEGA UNIFIED RECONCILIATION KERNEL v2")

    try:
        from truth_scanner import scan_ledger, scan_bank
        events = scan_ledger()
        wallets = scan_bank()
    except Exception as e:
        print("⚠️ scanner fallback:", e)
        events = []
        wallets = []

    graph = build_graph(events, wallets)

    errors = reconcile(wallets, graph["wallet_projection"])

    if errors:
        print("\n⚠️ RECONCILIATION ERRORS:")
        for e in errors[:10]:
            print(e)

    cli_view(graph)

    snap = seal_snapshot(graph)

    print("\n📸 SNAPSHOT HASH:", snap["hash"])


if __name__ == "__main__":
    main()
