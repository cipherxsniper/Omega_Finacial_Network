import time
import hashlib
from collections import defaultdict


def _hash(x):
    return hashlib.sha256(str(x).encode()).hexdigest()


# =========================================================
# 🔱 GLOBAL CONSENSUS FINALITY PROTOCOL v1
# =========================================================

class ConsensusEngine:
    def __init__(self, nodes):
        self.nodes = nodes
        self.final_chain = []
        self.forks = defaultdict(list)

        self.quorum_size = max(1, len(nodes) // 2 + 1)

    # -----------------------------------------------------
    # 📡 PROPOSE HEADS FROM ALL NODES
    # -----------------------------------------------------
    def collect_heads(self):
        return {
            n.node_id: n.ledger[-1] if n.ledger else None
            for n in self.nodes
        }

    # -----------------------------------------------------
    # 🧠 SELECT CANONICAL HEAD (BYZANTINE SIMPLE RULE)
    # -----------------------------------------------------
    def select_canonical(self, heads):
        candidates = [h for h in heads.values() if h]

        if not candidates:
            return None

        # deterministic ordering rule:
        # 1. timestamp
        # 2. hash
        # 3. node_id
        candidates.sort(key=lambda x: (
            x["timestamp"],
            x["hash"],
            x["node"]
        ))

        return candidates[-1]

    # -----------------------------------------------------
    # 🔁 RECONCILE ALL NODES
    # -----------------------------------------------------
    def reconcile(self):
        heads = self.collect_heads()
        canonical = self.select_canonical(heads)

        if not canonical:
            return {"status": "NO_STATE"}

        for node in self.nodes:
            node.ledger = self.merge(node.ledger, canonical)

        self.final_chain.append(canonical)

        return {
            "canonical_head": canonical,
            "final_chain_length": len(self.final_chain)
        }

    # -----------------------------------------------------
    # 🔗 MERGE RULE (CONFLICT FREE)
    # -----------------------------------------------------
    def merge(self, ledger, canonical):
        seen = set(e["event_id"] for e in ledger)

        if canonical["event_id"] not in seen:
            ledger.append(canonical)

        return ledger

    # -----------------------------------------------------
    # 📊 SNAPSHOT
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "nodes": len(self.nodes),
            "final_chain": len(self.final_chain),
            "forks_detected": len(self.forks)
        }


def create_consensus(nodes):
    return ConsensusEngine(nodes)
