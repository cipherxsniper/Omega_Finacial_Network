from decimal import Decimal
import time
import uuid
from collections import defaultdict

# =========================================================
# 🧾 EVENT SOURCED TRANSACTION ENGINE
# =========================================================

class TransactionEngine:
    def __init__(self, sink):
        self.sink = sink
        self.ledger = []  # append-only event store
        self.state = defaultdict(lambda: Decimal("0"))

    # -----------------------------------------------------
    # 🔱 CORE EVENT WRITER
    # -----------------------------------------------------
    def _emit(self, event_type, payload):
        event = {
            "event_id": str(uuid.uuid4()),
            "type": event_type,
            "payload": payload,
            "timestamp": time.time()
        }

        self.ledger.append(event)
        return event

    # -----------------------------------------------------
    # 💰 CREDIT
    # -----------------------------------------------------
    def credit(self, wallet, amount):
        amt = Decimal(str(amount))

        self.state[wallet] += amt

        return self._emit("CREDIT", {
            "wallet": wallet,
            "amount": str(amt)
        })

    # -----------------------------------------------------
    # 🔻 DEBIT
    # -----------------------------------------------------
    def debit(self, wallet, amount):
        amt = Decimal(str(amount))

        self.state[wallet] -= amt

        return self._emit("DEBIT", {
            "wallet": wallet,
            "amount": str(amt)
        })

    # -----------------------------------------------------
    # 🔁 TRANSFER
    # -----------------------------------------------------
    def transfer(self, src, dst, amount):
        amt = Decimal(str(amount))

        self.state[src] -= amt
        self.state[dst] += amt

        return self._emit("TRANSFER", {
            "from": src,
            "to": dst,
            "amount": str(amt)
        })

    # -----------------------------------------------------
    # 📸 SNAPSHOT
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "snapshot_id": str(uuid.uuid4()),
            "state": {k: str(v) for k, v in self.state.items()},
            "ledger_size": len(self.ledger)
        }

# =========================================================
# 🧠 FACTORY
# =========================================================
def create_transaction_engine(sink):
    return TransactionEngine(sink)
