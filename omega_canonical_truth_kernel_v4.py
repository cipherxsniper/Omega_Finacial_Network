# =========================================================
# 🔌 OMEGA DEPENDENCY BINDING LAYER (REQUIRED RUNTIME CONTRACT)
# =========================================================

try:
    from omega_core.runtime import (
        scan_ledger,
        scan_bank,
sink = create_sink()
inject_genesis(sink, GENESIS_WALLET, "56000000000")
        build_truth_graph,
        reconcile,
        seal_snapshot,
    )
except Exception as e:
    raise RuntimeError(
        "❌ OMEGA RUNTIME BINDING FAILURE: "
        "Core engine dependencies not found. "
        "Ensure Omega-Core is installed and importable."
    ) from e

# =========================================================
# 🔱 OMEGA CANONICAL TRUTH KERNEL v4
# Founder-Level Deterministic Financial Operating Engine
# =========================================================

from decimal import Decimal
from collections import defaultdict
import hashlib
import json
from decimal import Decimal
import json

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)
from omega_core.runtime import create_sink
import time


# =========================================================
# 🧠 SAFE SERIALIZATION LAYER (NO DECIMAL FAILURES EVER)
# =========================================================
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


# =========================================================
# 🔐 HASH ENGINE (IMMUTABLE STATE)
# =========================================================
def hash_state(obj):
    blob = json.dumps(obj, cls=DecimalEncoder, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()


# =========================================================
# 🧱 LIQUIDITY ENGINE (DERIVED STATE ONLY)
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
# 🔱 EXECUTION PIPELINE (CANONICAL FLOW)
# =========================================================
def run_kernel():
    sink = create_sink()
    print("🔱 OMEGA CANONICAL TRUTH KERNEL v4\n")

    # -----------------------------------------------------
    # INGESTION LAYER
    # -----------------------------------------------------
    ledger_events = scan_ledger()
    wallets = scan_bank()

    # -----------------------------------------------------
    # GRAPH COMPILATION (STATE MACHINE BUILD)
    # -----------------------------------------------------
    graph = build_truth_graph(ledger_events, wallets)

    # -----------------------------------------------------
    # GENESIS BOOTSTRAP (ONLY IF EMPTY SYSTEM)
    # -----------------------------------------------------
    if not ledger_events:
sink = create_sink()
inject_genesis(sink, GENESIS_WALLET, "56000000000")

        ledger_events = scan_ledger()
        graph = build_truth_graph(ledger_events, wallets)

    # -----------------------------------------------------
    # LIQUIDITY LAYER (DERIVED STATE)
    # -----------------------------------------------------
    graph = attach_liquidity(graph)

    # -----------------------------------------------------
    # RECONCILIATION LAYER (DRIFT DETECTION)
    # -----------------------------------------------------
    errors = reconcile(wallets, graph["wallet_projection"])

    # -----------------------------------------------------
    # SNAPSHOT LAYER (IMMUTABLE SEAL)
    # -----------------------------------------------------
    snapshot = {
        "graph_hash": hash_state(graph),
        "snapshot": graph,
        "errors": errors,
        "timestamp": time.time()
    }

    print("── LIQUIDITY ──")
    print(graph["liquidity"]["total_system_liquidity"])

    print("\n── SNAPSHOT HASH ──")
    print(snapshot["graph_hash"])

    return snapshot


# =========================================================
# 🚀 ENTRYPOINT
# =========================================================
if __name__ == "__main__":
    run_kernel()

