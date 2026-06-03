from decimal import Decimal
import hashlib
import time
import json
import uuid


def _hash(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


class SettlementEngine:
    """
    🔱 FINALITY LAYER (STRIPE-STYLE CLEARING SYSTEM)
    - Accepts transaction stream
    - Batches settlement rounds
    - Applies deterministic clearing
    - Produces immutable final state
    """

    def __init__(self, ledger, identity_engine, policy_engine):
        self.ledger = ledger
        self.identity = identity_engine
        self.policy = policy_engine

        self.pending_batch = []
        self.settled_batches = []

    # -------------------------------
    # 🧾 INCOMING TX STREAM
    # -------------------------------
    def submit(self, tx):
        tx["tx_id"] = str(uuid.uuid4())
        tx["timestamp"] = time.time()
        self.pending_batch.append(tx)
        return {"status": "QUEUED", "tx_id": tx["tx_id"]}

    # -------------------------------
    # ⚡ CLEARING ENGINE
    # -------------------------------
    def clear_batch(self):
        results = []

        for tx in self.pending_batch:
            try:
                result = self.policy.execute(tx)

                if result["status"] != "ACCEPTED":
                    results.append({
                        "tx_id": tx["tx_id"],
                        "status": "REJECTED"
                    })
                    continue

                self._apply(tx)
                results.append({
                    "tx_id": tx["tx_id"],
                    "status": "SETTLED"
                })

            except Exception as e:
                results.append({
                    "tx_id": tx["tx_id"],
                    "status": "FAILED",
                    "error": str(e)
                })

        batch_snapshot = {
            "batch_id": str(uuid.uuid4()),
            "timestamp": time.time(),
            "results": results,
            "batch_hash": _hash(results)
        }

        self.settled_batches.append(batch_snapshot)
        self.pending_batch = []

        return batch_snapshot

    # -------------------------------
    # 💰 APPLY STATE MUTATION
    # -------------------------------
    def _apply(self, tx):
        t = tx["type"]

        if t == "CREDIT":
            self.ledger.credit(tx["wallet"], tx["amount"])

        elif t == "DEBIT":
            self.ledger.debit(tx["wallet"], tx["amount"])

        elif t == "TRANSFER":
            self.ledger.transfer(tx["from"], tx["to"], tx["amount"])

    # -------------------------------
    # 📸 FINAL LEDGER SNAPSHOT
    # -------------------------------
    def snapshot(self):
        return {
            "snapshot_id": str(uuid.uuid4()),
            "settled_batches": len(self.settled_batches),
            "pending": len(self.pending_batch),
            "ledger_state": self.ledger.store,
            "audit_hash": _hash(self.ledger.store)
        }


def create_settlement_engine(ledger, identity, policy):
    return SettlementEngine(ledger, identity, policy)
