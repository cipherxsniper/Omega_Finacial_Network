from decimal import Decimal, InvalidOperation
from collections import defaultdict
import hashlib
import json
from decimal import Decimal

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)
from datetime import datetime
def safe(o):
def hash_graph(graph):
    blob = json.dumps(safe(graph), sort_keys=True, default=str).encode()
def replay(events):
        "accounts": defaultdict(lambda: Decimal("0")),
def build_entity_map(wallets):
def compute_liquidity(graph, account_to_wallet):
    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))
    exposure = defaultdict(lambda: Decimal("0"))
def reconcile(wallets, projection, wallet_to_account):
def seal_snapshot(graph):
def build_graph(events, wallets):

    graph["liquidity"] = attach_liquidity(graph)
    return graph
def cli_view(graph):
def main():
        from truth_scanner import scan_ledger, scan_bank

ledger_events = scan_ledger()
wallets = scan_bank()

# 🧠 BUILD GRAPH FIRST (RAW TRUTH STATE)
graph = build_truth_graph(ledger_events, wallets)

# 🔱 GENESIS ONLY IF SYSTEM IS EMPTY
if not ledger_events:
    inject_genesis(sink, GENESIS_WALLET, "56000000000")

    # IMPORTANT: rebuild graph after genesis injection
    ledger_events = scan_ledger()
    graph = build_truth_graph(ledger_events, wallets)

# 🌊 LIQUIDITY DERIVATION LAYER (PURE FUNCTION)
graph = attach_liquidity(graph)

# 🔁 RECONCILIATION LAYER (BANK vs LEDGER DRIFT DETECTION)
errors = reconcile(wallets, graph["wallet_projection"])

# 📸 SNAPSHOT FINALIZATION (IMMUTABLE STATE SEAL)
snapshot = seal_snapshot(graph)

