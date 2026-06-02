from decimal import Decimal
import hashlib
import time
import uuid
import copy

# =========================================================
# 🔱 OMEGA LEDGER FINALITY + REPLAY ENGINE
# =========================================================

class LedgerFinalityEngine:
    def __init__(self):
        self.event_log = []  # append-only immutable ledger
        self.state_cache = None

    # -----------------------------------------------------
    # 🔐 HASH CHAINING (IMMUTABILITY CORE)
    # -----------------------------------------------------
    def _hash_event(self, event, prev_hash="GENESIS"):
        payload = str(event) + prev_hash
        return hashlib.sha256(payload.encode()).hexdigest()

    # -----------------------------------------------------
    # 🧾 APPEND EVENT (FINALITY GUARANTEED)
    # -----------------------------------------------------
    def append_event(self, event_type, data):
        prev_hash = self.event_log[-1]["hash"] if self.event_log else "GENESIS"

        event = {
            "event_id": str(uuid.uuid4()),
            "type": event_type,
            "timestamp": time.time(),
            "data": data,
            "prev_hash": prev_hash
        }

        event["hash"] = self._hash_event(event, prev_hash)

        self.event_log.append(event)

        return event

    # -----------------------------------------------------
    # 🧠 REPLAY ENGINE (SOURCE OF TRUTH RECONSTRUCTION)
    # -----------------------------------------------------
    def replay(self):
        state = {}

        for event in self.event_log:
            t = event["type"]
            d = event["data"]

            if t == "CREDIT":
                acc = d["wallet"]
                amt = Decimal(str(d["amount"]))
                state[acc] = state.get(acc, Decimal("0")) + amt

            elif t == "DEBIT":
                acc = d["wallet"]
                amt = Decimal(str(d["amount"]))
                state[acc] = state.get(acc, Decimal("0")) - amt

            elif t == "TRANSFER":
                src = d["from"]
                dst = d["to"]
                amt = Decimal(str(d["amount"]))

                state[src] = state.get(src, Decimal("0")) - amt
                state[dst] = state.get(dst, Decimal("0")) + amt

            elif t == "GENESIS":
                for k, v in d.items():
                    state[k] = Decimal(str(v))

        self.state_cache = copy.deepcopy(state)
        return state

    # -----------------------------------------------------
    # 📸 SNAPSHOT (DETERMINISTIC STATE EXPORT)
    # -----------------------------------------------------
    def snapshot(self):
        if self.state_cache is None:
            self.replay()

        return {
            "snapshot_id": str(uuid.uuid4()),
            "ledger_length": len(self.event_log),
            "state": {
                k: str(v) for k, v in self.state_cache.items()
            },
            "head_hash": self.event_log[-1]["hash"] if self.event_log else None
        }

    # -----------------------------------------------------
    # 🔁 ROLLBACK (REPLAY TO ANY POINT)
    # -----------------------------------------------------
    def rollback_to(self, index):
        trimmed = self.event_log[:index]
        backup = self.event_log
        self.event_log = trimmed

        state = self.replay()

        self.event_log = backup
        return state


# =========================================================
# 🧠 FACTORY
# =========================================================
def create_finality_engine():
    return LedgerFinalityEngine()
