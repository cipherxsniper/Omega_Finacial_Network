import time
import uuid
from decimal import Decimal

# Simulated merchant database
MERCHANT_DB = {
    "AMAZON": {"risk": 0.2},
    "WALMART": {"risk": 0.1},
    "UNKNOWN": {"risk": 0.7}
}

def resolve_merchant(name: str):
    return MERCHANT_DB.get(name.upper(), MERCHANT_DB["UNKNOWN"])


def create_payment_intent(card, merchant, amount):
    return {
        "intent_id": str(uuid.uuid4()),
        "card_id": card["card_id"],
        "merchant": merchant,
        "amount": float(amount),
        "created_at": time.time(),
        "status": "CREATED"
    }
