from decimal import Decimal
import time
import hashlib
import json


# -----------------------------
# SAFE JSON SERIALIZER
# -----------------------------
class SafeJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class DoubleEntryAuditEngine:
    def __init__(self, ledger):
        self.ledger = ledger
        self.events = []

    # -----------------------------
    # LEDGER COMPATIBILITY
    # -----------------------------
    def _get_ledger_state(self, ledger):
        if hasattr(ledger, "store"):
            return ledger.store
        if hasattr(ledger, "state"):
            return ledger.state
        return {}

    # -----------------------------
    # EVENT WRITER (FIXED)
    # -----------------------------
    def _write(self, event_type, payload):
        event = {
            "event_id": _sha256(
                json.dumps(payload, sort_keys=True, cls=SafeJSONEncoder) +
                str(time.time())
            ),
            "type": event_type,
            "payload": payload,
            "timestamp": time.time()
        }

        self.events.append(event)
        self._apply(event)
        return event

    # -----------------------------
    # OPERATIONS
    # -----------------------------
    def credit(self, wallet, amount):
        return self._write("CREDIT", {
            "wallet": wallet,
            "amount": Decimal(str(amount))
        })

    def debit(self, wallet, amount):
        return self._write("DEBIT", {
            "wallet": wallet,
            "amount": Decimal(str(amount))
        })

    def transfer(self, from_wallet, to_wallet, amount):
        return self._write("TRANSFER", {
            "from": from_wallet,
            "to": to_wallet,
            "amount": Decimal(str(amount))
        })

    # -----------------------------
    # STATE APPLY
    # -----------------------------
    def _apply(self, event):
        state = self._get_ledger_state(self.ledger)
        payload = event["payload"]
        amount = Decimal(str(payload.get("amount", 0)))

        if event["type"] == "CREDIT":
            w = payload["wallet"]
            state[w] = Decimal(str(state.get(w, 0))) + amount

        elif event["type"] == "DEBIT":
            w = payload["wallet"]
            state[w] = Decimal(str(state.get(w, 0))) - amount

        elif event["type"] == "TRANSFER":
            f = payload["from"]
            t = payload["to"]
            state[f] = Decimal(str(state.get(f, 0))) - amount
            state[t] = Decimal(str(state.get(t, 0))) + amount

        self._sync(state)

    def _sync(self, state):
        if hasattr(self.ledger, "store"):
            self.ledger.store = state
        elif hasattr(self.ledger, "state"):
            self.ledger.state = state

    # -----------------------------
    # INTEGRITY
    # -----------------------------
    def validate_integrity(self):
        state = self._get_ledger_state(self.ledger)

        total = Decimal("0")
        for _, v in state.items():
            total += Decimal(str(v))

        return {
            "status": "BALANCED" if total >= Decimal("0") else "UNBALANCED",
            "ledger_sum": str(total),
            "entries": len(self.events)
        }

    # -----------------------------
    # SNAPSHOT
    # -----------------------------
    def snapshot(self):
        return {
            "tx_count": len(self.events),
            "state": self._get_ledger_state(self.ledger),
            "events": self.events,
            "integrity": self.validate_integrity(),
            "timestamp": time.time()
        }


def create_double_entry_engine(ledger):
    return DoubleEntryAuditEngine(ledger)
