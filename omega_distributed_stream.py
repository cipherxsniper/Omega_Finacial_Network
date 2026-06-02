import time
import uuid
import hashlib
from collections import defaultdict


def _hash(x):
    return hashlib.sha256(str(x).encode()).hexdigest()


# =========================================================
# 🔱 OMEGA DISTRIBUTED STREAM FABRIC
# =========================================================

class Node:
    def __init__(self, node_id):
        self.node_id = node_id
        self.peers = set()

        # event log
        self.ledger = []

        # vector clock (simplified)
        self.clock = defaultdict(int)

    # -----------------------------------------------------
    # 🔗 CONNECT NODES
    # -----------------------------------------------------
    def connect(self, other):
        self.peers.add(other)
        other.peers.add(self)

    # -----------------------------------------------------
    # 📥 APPEND EVENT
    # -----------------------------------------------------
    def append_event(self, event_type, payload):
        self.clock[self.node_id] += 1

        event = {
            "event_id": str(uuid.uuid4()),
            "node": self.node_id,
            "type": event_type,
            "payload": payload,
            "clock": dict(self.clock),
            "timestamp": time.time(),
            "hash": _hash(payload)
        }

        self.ledger.append(event)
        return event

    # -----------------------------------------------------
    # 📡 BROADCAST EVENT
    # -----------------------------------------------------
    def broadcast(self, event):
        for peer in self.peers:
            peer.receive(event)

    # -----------------------------------------------------
    # 📥 RECEIVE EVENT (REPLICATION LOGIC)
    # -----------------------------------------------------
    def receive(self, event):
        # idempotency check
        if any(e["event_id"] == event["event_id"] for e in self.ledger):
            return

        self.ledger.append(event)

    # -----------------------------------------------------
    # 🌐 GLOBAL VIEW (MERGED STATE)
    # -----------------------------------------------------
    def global_view(self):
        state = defaultdict(float)

        for event in self.ledger:
            p = event["payload"]
            t = event["type"]

            if t == "CREDIT":
                state[p["wallet"]] += float(p["amount"])

            elif t == "DEBIT":
                state[p["wallet"]] -= float(p["amount"])

            elif t == "TRANSFER":
                state[p["from"]] -= float(p["amount"])
                state[p["to"]] += float(p["amount"])

        return {
            "node_id": self.node_id,
            "wallets": dict(state),
            "ledger_size": len(self.ledger)
        }


def create_node(node_id):
    return Node(node_id)
