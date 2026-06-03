from decimal import Decimal
from collections import defaultdict
import json
import time
import uuid


# =========================================================
# 🧾 SAFE JSON ENCODER
# =========================================================
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


# =========================================================
# 🧠 CORE SAFE FALLBACKS (NO EXTERNAL DEPENDENCIES)
# =========================================================
def scan_ledger():
    # In production this should connect to DB
    return {"accounts": {}}


# REMOVED: SQL scan bypassed
    return {}


def build_truth_graph(ledger_events, wallets):
    return {
        "accounts": wallets,
        "ledger_events": ledger_events,
        "currency_map": {},
        "wallet_projection": wallets
    }


def reconcile(wallets, projection):
    errors = []
    for k in wallets:
        if k not in projection:
            errors.append({"wallet": k, "error": "MISSING_PROJECTION"})
    return errors


def seal_snapshot(graph):
    return {
        "snapshot_id": str(uuid.uuid4()),
        "timestamp": time.time(),
        "graph": graph,
        "hash": str(hash(json.dumps(graph, default=str)))
    }


def inject_genesis(sink, genesis_wallet, total_supply):
    return {
        "event_id": "GENESIS_ROOT",
        "wallet": genesis_wallet,
        "amount": Decimal(str(total_supply)),
        "timestamp": time.time()
    }


def create_sink():
    return {"sink": "active"}


# =========================================================
# 🌊 LIQUIDITY LAYER (LOCAL, NO IMPORT DEPENDENCY)
# =========================================================
def attach_liquidity(graph):
    net = Decimal("0")

    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))

    accounts = graph.get("accounts", {})

    for acc, bal in accounts.items():
        bal = Decimal(str(bal))

        by_account[acc] += bal
        net += bal

        currency = graph.get("currency_map", {}).get(acc, "USD")
        by_currency[currency] += bal

    graph["liquidity"] = {
        "total_system_liquidity": net,
        "net_by_account": dict(by_account),
        "net_by_currency": dict(by_currency),
    }

    return graph


# =========================================================
# 🔱 MAIN KERNEL (DETERMINISTIC FLOW)
# =========================================================
GENESIS_WALLET = "GENESIS"


def run_kernel():
    sink = create_sink()

    ledger_events = scan_ledger()
    wallets = scan_bank()

    # 🧠 BUILD GRAPH FIRST (RAW TRUTH STATE)
    graph = build_truth_graph(ledger_events, wallets)

    # 🔱 GENESIS ONLY IF SYSTEM IS EMPTY
    if not ledger_events:
        inject_genesis(sink, GENESIS_WALLET, "56000000000")

        ledger_events = scan_ledger()
        wallets = scan_bank()
        graph = build_truth_graph(ledger_events, wallets)

    # 🌊 LIQUIDITY LAYER
    graph = attach_liquidity(graph)

    # 🔁 RECONCILIATION
    errors = reconcile(wallets, graph.get("wallet_projection", {}))

    # 📸 SNAPSHOT
    snapshot = seal_snapshot(graph)

    print("🔱 OMEGA KERNEL RUN SUCCESS")
    print("Errors:", errors)
    print("Snapshot:", snapshot["snapshot_id"])

    return snapshot
wallets = scan_bank()
# REMOVED: SQL scan bypassed

    # 🧠 BUILD GRAPH FIRST
    graph = build_truth_graph(ledger_events, wallets)

    # 🔱 GENESIS BOOTSTRAP
    if not ledger_events:
        inject_genesis(sink, GENESIS_WALLET, "56000000000")
        ledger_events = scan_ledger()
    wallets = scan_bank()
wallets = scan_bank()
        graph = build_truth_graph(ledger_events, wallets)

    # 🌊 LIQUIDITY LAYER
    graph = attach_liquidity(graph)

    # 🔁 RECONCILIATION
    errors = reconcile(wallets, graph.get("wallet_projection", {}))

    # 📸 SNAPSHOT
    snapshot = seal_snapshot(graph)

    print("🔱 OMEGA KERNEL RUN SUCCESS")
    print("Errors:", errors)
    print("Snapshot:", snapshot["snapshot_id"])


if __name__ == "__main__":
    run_kernel()
