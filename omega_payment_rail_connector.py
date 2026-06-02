import time
import uuid
import hashlib
from decimal import Decimal


def _hash(x):
    return hashlib.sha256(str(x).encode()).hexdigest()


# =========================================================
# 🔱 LIVE PAYMENT RAIL CONNECTOR (STRIPE / BANK ABSTRACTION)
# =========================================================

class PaymentRailConnector:
    def __init__(self, ledger, settlement_network):
        self.ledger = ledger
        self.network = settlement_network

        self.outbound_queue = []
        self.inbound_buffer = []

        self.reconciliation_log = []

    # -----------------------------------------------------
    # 📥 INBOUND PAYMENT (BANK / STRIPE WEBHOOK)
    # -----------------------------------------------------
    def ingest_inbound(self, payment):
        payment_id = payment.get("payment_id", str(uuid.uuid4()))

        wrapped = {
            "payment_id": payment_id,
            "direction": "INBOUND",
            "timestamp": time.time(),
            "payload": payment,
            "hash": _hash(payment)
        }

        self.inbound_buffer.append(wrapped)

        # immediately route into settlement network
        self.network.ingest({
            "type": payment["type"],
            "wallet": payment.get("wallet"),
            "from": payment.get("from"),
            "to": payment.get("to"),
            "amount": payment["amount"],
            "tx_id": payment_id
        })

        return {"status": "RECEIVED", "payment_id": payment_id}

    # -----------------------------------------------------
    # 📤 OUTBOUND PAYMENT (PAYOUT ENGINE)
    # -----------------------------------------------------
    def send_outbound(self, payout):
        payout_id = str(uuid.uuid4())

        tx = {
            "payout_id": payout_id,
            "direction": "OUTBOUND",
            "timestamp": time.time(),
            "payload": payout,
            "hash": _hash(payout)
        }

        self.outbound_queue.append(tx)

        # ledger mutation
        self.ledger.append({
            "type": "DEBIT",
            "wallet": payout["wallet"],
            "amount": payout["amount"],
            "tx_id": payout_id
        })

        return {"status": "SENT", "payout_id": payout_id}

    # -----------------------------------------------------
    # 🔁 RECONCILIATION ENGINE
    # -----------------------------------------------------
    def reconcile(self):
        ledger_state = self.ledger.replay()
        network_snapshot = self.network.snapshot()

        report = {
            "ledger_state": ledger_state,
            "settled_batches": network_snapshot["settled_batches"],
            "inbound_count": len(self.inbound_buffer),
            "outbound_count": len(self.outbound_queue),
            "timestamp": time.time()
        }

        self.reconciliation_log.append(report)

        return report

    # -----------------------------------------------------
    # 📊 SNAPSHOT
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "inbound_buffer": len(self.inbound_buffer),
            "outbound_queue": len(self.outbound_queue),
            "reconciliation_runs": len(self.reconciliation_log)
        }


def create_payment_connector(ledger, settlement_network):
    return PaymentRailConnector(ledger, settlement_network)
