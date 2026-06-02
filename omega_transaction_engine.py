import uuid
import time
from decimal import Decimal

# ----------------------------
# EVENT FACTORY (CANONICAL)
# ----------------------------

def _event(event_type, wallet_id, amount, currency="USD", ref=None, meta=None):
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "wallet_id": wallet_id,
        "amount": str(amount),
        "currency": currency,
        "timestamp": time.time(),
        "reference_id": ref,
        "meta": meta or {}
    }


# ----------------------------
# CORE TRANSACTION ENGINE
# ----------------------------

class OmegaTransactionEngine:

    def __init__(self, sink):
        self.sink = sink

    # ------------------------
    # CREDIT
    # ------------------------
    def credit(self, wallet_id, amount, currency="USD", meta=None):
        event = _event(
            "CREDIT",
            wallet_id,
            Decimal(amount),
            currency,
            meta=meta
        )
        self.sink.ingest_event(event)
        return event

    # ------------------------
    # DEBIT
    # ------------------------
    def debit(self, wallet_id, amount, currency="USD", meta=None):
        event = _event(
            "DEBIT",
            wallet_id,
            Decimal(amount),
            currency,
            meta=meta
        )
        self.sink.ingest_event(event)
        return event

    # ------------------------
    # TRANSFER (ATOMIC 2-EVENT TRANSACTION)
    # ------------------------
    def transfer(self, from_wallet, to_wallet, amount, currency="USD"):
        tx_id = str(uuid.uuid4())

        debit_event = _event(
            "DEBIT",
            from_wallet,
            Decimal(amount),
            currency,
            ref=tx_id,
            meta={"type": "TRANSFER_OUT"}
        )

        credit_event = _event(
            "CREDIT",
            to_wallet,
            Decimal(amount),
            currency,
            ref=tx_id,
            meta={"type": "TRANSFER_IN"}
        )

        self.sink.ingest_event(debit_event)
        self.sink.ingest_event(credit_event)

        return {
            "transaction_id": tx_id,
            "debit": debit_event,
            "credit": credit_event
        }


    # ------------------------
    # REVERSAL (COMPENSATING ENTRY MODEL)
    # ------------------------
    def reverse(self, original_event):
        inverse_type = "CREDIT" if original_event["event_type"] == "DEBIT" else "DEBIT"

        reversal = _event(
            inverse_type,
            original_event["wallet_id"],
            Decimal(original_event["amount"]),
            original_event.get("currency", "USD"),
            ref=original_event["event_id"],
            meta={
                "type": "REVERSAL",
                "reverses": original_event["event_id"]
            }
        )

        self.sink.ingest_event(reversal)
        return reversal


# ----------------------------
# FACTORY
# ----------------------------

def create_transaction_engine(sink):
    return OmegaTransactionEngine(sink)
