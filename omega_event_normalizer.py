import uuid

def normalize_event(event: dict):
    """
    FORCE FLAT FINTECH EVENT SCHEMA
    """

    return {
        "event_id": str(event.get("event_id", uuid.uuid4())),
        "type": str(event.get("type", "UNKNOWN")),
        "wallet_id": str(event.get("wallet_id", "UNKNOWN")),
        "account_type": str(event.get("account_type", "TREASURY")),
        "account_id": str(event.get("account_id", "")),
        "direction": str(event.get("direction", "CREDIT")),
        "amount": float(event.get("amount", 0)),
        "currency": str(event.get("currency", "USD")),
        "timestamp": float(event.get("timestamp", 0))
    }
