from decimal import Decimal
import hashlib
import uuid
import time
from collections import defaultdict

# =========================================================
# 🔱 OMEGA DISTRIBUTED LEDGER FINALITY ENGINE
# =========================================================

class DistributedLedgerNode:
    def __init__(self, node_id):
        self.node_id = node_id
        self.ledger = []  # local event log
        self.peers = []
        self.state = defaultdict(lambda: Decimal("0"))

    # -----------------------------------------------------
    # 🔐 HASH EVENT (GLOBAL CONSISTENCY KEY)
    # -----------------------------------------------------
    def _hash(self, event):
        return hashlib.sha256(str(event).encode()).hexdigest()

    # -----------------------------------------------------
    # 🧾 LOCAL EVENT APPEND
    # -----------------------------------------------------
    def append_event(self, event_type, payload):
        event = {
            "event_id": str(uuid.uuid4()),
            "node": self.node_id,
            "type": event_type,
            "payload": payload,
            "timestamp": time.time()
        }

        event["hash"] = self._hash(event)

        self.ledger.append(event)
        return event

    # -----------------------------------------------------
    # 🔁 APPLY EVENT TO STATE
    # -----------------------------------------------------
    def apply(self, event):
        t = event["type"]
        d = event["payload"]

        if t == "CREDIT":
            self.state[d["wallet"]] += Decimal(str(d["amount"]))

        elif t == "DEBIT":
            self.state[d["wallet"]] -= Decimal(str(d["amount"]))

        elif t == "TRANSFER":
            self.state[d["from"]] -= Decimal(str(d["amount"]))
            self.state[d["to"]] += Decimal(str(d["amount"]))

    # -----------------------------------------------------
    # 🌊 REPLAY LOCAL LEDGER
    # -----------------------------------------------------
    def replay(self):
        self.state.clear()
        for e in self.ledger:
            self.apply(e)

    # -----------------------------------------------------
    # 🌐 BROADCAST TO PEERS
    # -----------------------------------------------------
    def broadcast(self, event):
        for peer in self.peers:
            peer.receive(event)

    # -----------------------------------------------------
    # 📥 RECEIVE EVENT (CONFLICT-FREE MERGE)
    # -----------------------------------------------------
    def receive(self, event):
        if not any(e["hash"] == event["hash"] for e in self.ledger):
            self.ledger.append(event)
            self.apply(event)

    # -----------------------------------------------------
    # 🔗 CONNECT NODE
    # -----------------------------------------------------
    def connect(self, peer):
        if peer not in self.peers:
            self.peers.append(peer)

    # -----------------------------------------------------
    # 🧠 GLOBAL RECONCILIATION VIEW
    # -----------------------------------------------------
    def global_view(self):
        combined = defaultdict(lambda: Decimal("0"))

        for peer in self.peers + [self]:
            for k, v in peer.state.items():
                combined[k] += Decimal(str(v))

        return {
            "node_id": self.node_id,
            "wallets": {k: str(v) for k, v in combined.items()},
            "ledger_size": len(self.ledger)
        }

# =========================================================
# 🧠 FACTORY
# =========================================================
def create_node(node_id=None):
    return DistributedLedgerNode(node_id or str(uuid.uuid4()))
