import hashlib
import json
import time
import uuid


def _hash(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


class ConsensusNode:
    def __init__(self, node_id):
        self.node_id = node_id
        self.peers = []
        self.ledger = []
        self.state = {}

    def connect(self, other):
        if other not in self.peers:
            self.peers.append(other)

    def append_event(self, event_type, payload):
        event = {
            "event_id": str(uuid.uuid4()),
            "node": self.node_id,
            "type": event_type,
            "payload": payload,
            "timestamp": time.time()
        }

        self.ledger.append(event)
        self._apply(event)
        self.broadcast(event)

    def _apply(self, event):
        t = event["type"]
        p = event["payload"]

        if t == "CREDIT":
            w = p["wallet"]
            self.state[w] = float(self.state.get(w, 0)) + float(p["amount"])

        if t == "TRANSFER":
            f = p["from"]
            to = p["to"]
            amt = float(p["amount"])

            self.state[f] = float(self.state.get(f, 0)) - amt
            self.state[to] = float(self.state.get(to, 0)) + amt

    def broadcast(self, event):
        for peer in self.peers:
            peer.receive(event)

    def receive(self, event):
        if event["event_id"] in [e["event_id"] for e in self.ledger]:
            return

        self.ledger.append(event)
        self._apply(event)

    # -----------------------------------------------------
    # 🔱 CONFLICT RESOLVER (DETERMINISTIC FINALITY RULE)
    # -----------------------------------------------------
    def resolve_conflicts(self, other_node):
        combined = self.ledger + other_node.ledger

        # deterministic ordering: timestamp + hash tie-break
        combined.sort(key=lambda x: (_hash(x), x["timestamp"]))

        self.ledger = combined
        other_node.ledger = combined

        self.state = self._rebuild()
        other_node.state = self._rebuild()

    def _rebuild(self):
        state = {}

        for e in self.ledger:
            t = e["type"]
            p = e["payload"]

            if t == "CREDIT":
                w = p["wallet"]
                state[w] = state.get(w, 0) + float(p["amount"])

            if t == "TRANSFER":
                f = p["from"]
                to = p["to"]
                amt = float(p["amount"])

                state[f] = state.get(f, 0) - amt
                state[to] = state.get(to, 0) + amt

        return state

    def global_view(self):
        return {
            "node_id": self.node_id,
            "wallets": self.state,
            "ledger_size": len(self.ledger)
        }


def create_node(node_id):
    return ConsensusNode(node_id)
