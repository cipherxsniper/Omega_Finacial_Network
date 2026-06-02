import time
import hashlib
import uuid
from decimal import Decimal


def _hash(x):
    return hashlib.sha256(str(x).encode()).hexdigest()


# =========================================================
# 🔱 PRODUCTION CLEARING NETWORK (STRIPE-LIKE CORE)
# =========================================================

class ClearingNetwork:
    def __init__(self, ledger):
        self.ledger = ledger
        self.pending_batch = []
        self.settled_batches = []
        self.processed_ids = set()

    # -----------------------------------------------------
    # 📥 INGEST EXTERNAL TRANSACTION
    # -----------------------------------------------------
    def ingest(self, tx):
        tx_id = tx.get("tx_id", str(uuid.uuid4()))

        # idempotency guard
        if tx_id in self.processed_ids:
            return {"status": "DUPLICATE_IGNORED"}

        self.processed_ids.add(tx_id)

        tx["_tx_id"] = tx_id
        tx["_timestamp"] = time.time()

        self.pending_batch.append(tx)

        return {"status": "QUEUED", "tx_id": tx_id}

    # -----------------------------------------------------
    # 🧾 CLEAR BATCH (SETTLEMENT FINALITY)
    # -----------------------------------------------------
    def clear_batch(self):
        results = []

        for tx in self.pending_batch:
            t = tx["type"]

            if t == "CREDIT":
                self.ledger.append(tx)

            elif t == "DEBIT":
                self.ledger.append(tx)

            elif t == "TRANSFER":
                self.ledger.append(tx)

            results.append({
                "tx_id": tx["_tx_id"],
                "status": "SETTLED"
            })

        batch_id = str(uuid.uuid4())

        self.settled_batches.append({
            "batch_id": batch_id,
            "tx_count": len(self.pending_batch),
            "timestamp": time.time(),
            "hash": _hash(self.pending_batch)
        })

        self.pending_batch = []

        return {
            "batch_id": batch_id,
            "results": results
        }

    # -----------------------------------------------------
    # 📡 SNAPSHOT (CLEARING STATE)
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "pending": len(self.pending_batch),
            "settled_batches": len(self.settled_batches),
            "processed_transactions": len(self.processed_ids)
        }


def create_settlement_network(ledger):
    return ClearingNetwork(ledger)
