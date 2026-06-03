from dataclasses import dataclass
from uuid import UUID, uuid4
from typing import Any
import time

def ensure_uuid(value):
    if isinstance(value, UUID):
        return str(value)
    try:
        return str(UUID(value))
    except:
        return str(uuid4())  # FORCE SAFE FALLBACK

def normalize_event(event: dict) -> dict:

    # FORCE EVENT ID TO UUID
    event_id = ensure_uuid(event.get("event_id"))

    return {
        "event_id": event_id,
        "type": str(event.get("type")),
        "wallet_id": event.get("wallet_id"),
        "account_type": event.get("account_type"),
        "account_id": event.get("account_id"),
        "direction": event.get("direction"),
        "amount": float(event.get("amount", 0) or 0),
        "currency": event.get("currency", "USD"),
        "merchant": event.get("merchant"),
        "timestamp": float(event.get("timestamp", time.time())),
        "raw": event  # preserved debug trace
    }
