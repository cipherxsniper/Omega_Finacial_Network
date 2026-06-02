from collections import defaultdict
import uuid
import time
import hashlib
from decimal import Decimal

# =========================================================
# 🔱 OMEGA GLOBAL FINANCIAL IDENTITY GRAPH ENGINE
# =========================================================

class IdentityGraphEngine:
    def __init__(self, root_identity="THOMAS_LEE_HARVEY"):
        self.root_identity = root_identity

        # wallet -> identity mapping
        self.wallet_to_identity = {}

        # identity -> wallets
        self.identity_graph = defaultdict(list)

        # ledger links across systems/nodes
        self.cross_ledger_map = defaultdict(set)

        # fraud / anomaly edges (future expansion)
        self.risk_edges = defaultdict(list)

    # -----------------------------------------------------
    # 🔐 HASH IDENTITY LINK
    # -----------------------------------------------------
    def _hash_link(self, identity, wallet):
        return hashlib.sha256(f"{identity}:{wallet}".encode()).hexdigest()

    # -----------------------------------------------------
    # 🧠 BIND WALLET → IDENTITY
    # -----------------------------------------------------
    def bind_wallet(self, identity, wallet):
        self.wallet_to_identity[wallet] = identity

        if wallet not in self.identity_graph[identity]:
            self.identity_graph[identity].append(wallet)

        self.cross_ledger_map[identity].add(wallet)

    # -----------------------------------------------------
    # 🔱 ENSURE ROOT IDENTITY ANCHOR
    # -----------------------------------------------------
    def ensure_root(self):
        if self.root_identity not in self.identity_graph:
            self.identity_graph[self.root_identity] = []

    # -----------------------------------------------------
    # 🌐 RESOLVE IDENTITY FROM WALLET
    # -----------------------------------------------------
    def resolve_identity(self, wallet):
        return self.wallet_to_identity.get(wallet, "UNBOUND")

    # -----------------------------------------------------
    # 🔁 MERGE ACROSS LEDGERS
    # -----------------------------------------------------
    def merge_remote_graph(self, other_graph):
        for identity, wallets in other_graph.items():
            for w in wallets:
                self.bind_wallet(identity, w)

    # -----------------------------------------------------
    # 📊 FRAUD / ANOMALY EDGE REGISTRY
    # -----------------------------------------------------
    def flag_risk(self, wallet, reason):
        identity = self.resolve_identity(wallet)

        self.risk_edges[identity].append({
            "wallet": wallet,
            "reason": reason,
            "timestamp": time.time()
        })

    # -----------------------------------------------------
    # 🧾 GLOBAL VIEW (CLEAN IDENTITY SNAPSHOT)
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "snapshot_id": str(uuid.uuid4()),
            "root_identity": self.root_identity,
            "identity_graph": dict(self.identity_graph),
            "wallet_bindings": self.wallet_to_identity,
            "risk_edges": dict(self.risk_edges),
            "cross_ledger_links": {k: list(v) for k, v in self.cross_ledger_map.items()}
        }


# =========================================================
# 🧠 FACTORY
# =========================================================
def create_identity_engine():
    return IdentityGraphEngine()
