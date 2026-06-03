import time
import uuid
from omega_fraud_engine import fraud_gate
from omega_signing_engine import sign_transaction

TREASURY_SECRET = "OMEGA_TREASURY_SECRET_KEY"

def spend_treasury(event_id, amount, recipient):
    tx = {
        "event_id": event_id,
        "amount": float(amount),
        "recipient": recipient,
        "timestamp": time.time()
    }

    # STEP 1 — FRAUD CHECK
    if not fraud_gate(tx):
        return {"status": "REJECTED_FRAUD", "tx": tx}

    # STEP 2 — SIGN
    signature = sign_transaction(tx, TREASURY_SECRET)

    # STEP 3 — RETURN APPROVED TX
    return {
        "status": "APPROVED",
        "signature": signature,
        "tx": tx
    }
