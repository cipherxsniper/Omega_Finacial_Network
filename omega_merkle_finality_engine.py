import hashlib
import json
from datetime import datetime


# =========================================================
# 🔐 HASH UTIL
# =========================================================
def sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


# =========================================================
# 🌳 MERKLE TREE BUILDER
# =========================================================
def build_merkle_root(hashes):
    """
    Deterministic Merkle root construction
    """
    if not hashes:
        return sha256("EMPTY")

    layer = hashes[:]

    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])  # duplicate last

        new_layer = []

        for i in range(0, len(layer), 2):
            combined = sha256(layer[i] + layer[i + 1])
            new_layer.append(combined)

        layer = new_layer

    return layer[0]


# =========================================================
# 🔱 FINALITY ENGINE
# =========================================================
class MerkleFinalityEngine:
    def __init__(self):
        self.events = []
        self.event_hashes = []

    # -----------------------------------------------------
    # APPEND EVENT (IMMUTABLE INPUT)
    # -----------------------------------------------------
    def append(self, event: dict):
        payload = json.dumps(event, sort_keys=True)
        h = sha256(payload)

        self.events.append({
            "event": event,
            "hash": h,
            "timestamp": datetime.utcnow().isoformat()
        })

        self.event_hashes.append(h)

    # -----------------------------------------------------
    # MERKLE ROOT (GLOBAL FINALITY STATE)
    # -----------------------------------------------------
    def root(self):
        return build_merkle_root(self.event_hashes)

    # -----------------------------------------------------
    # SNAPSHOT (AUDITABLE FINAL STATE)
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "event_count": len(self.events),
            "merkle_root": self.root(),
            "head_hash": self.event_hashes[-1] if self.event_hashes else None,
            "timestamp": datetime.utcnow().isoformat()
        }

    # -----------------------------------------------------
    # REPLAY ENGINE (DETERMINISTIC RECONSTRUCTION)
    # -----------------------------------------------------
    def replay(self):
        state = {}

        for e in self.events:
            ev = e["event"]

            t = ev.get("type")

            if t == "CREDIT":
                w = ev["wallet"]
                state[w] = state.get(w, 0) + float(ev["amount"])

            elif t == "DEBIT":
                w = ev["wallet"]
                state[w] = state.get(w, 0) - float(ev["amount"])

            elif t == "TRANSFER":
                f = ev["from"]
                t_ = ev["to"]
                amt = float(ev["amount"])

                state[f] = state.get(f, 0) - amt
                state[t_] = state.get(t_, 0) + amt

        return state


# =========================================================
# FACTORY
# =========================================================
def create_merkle_engine():
    return MerkleFinalityEngine()
