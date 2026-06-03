import json
import time
from omega_event_router import route_event

def handle_stripe_webhook(payload: dict, signature: str):
    """
    ENTRY POINT: Stripe / Adyen / Issuer webhook ingestion
    """

    event_type = payload.get("type", "unknown")
    data = payload.get("data", {})

    event = {
        "event_id": payload.get("id"),
        "type": event_type,
        "amount": data.get("amount", 0),
        "currency": data.get("currency", "usd"),
        "wallet_id": data.get("wallet"),
        "merchant": data.get("merchant", "UNKNOWN"),
        "timestamp": time.time()
    }

    # 🔱 ROUTE INTO CORE EVENT SYSTEM
    return route_event(event)
