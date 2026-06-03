import uuid
import time

def safe_uuid(value):
    """
    ALWAYS returns a valid UUID string.
    Converts system labels into deterministic UUIDs.
    """

    if value is None:
        return str(uuid.uuid4())

    try:
        # already valid uuid?
        return str(uuid.UUID(str(value)))
    except Exception:
        # deterministic namespace UUID (stable mapping)
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, str(value)))


def to_omega_event(event: dict) -> dict:

    event_id = event.get("event_id") or str(uuid.uuid4())
    event_type = event.get("type") or "UNKNOWN"

    # 🔥 FIX: enforce UUID-only contract
    aggregate_id = safe_uuid(event.get("wallet_id") or event.get("account_id") or "SYSTEM")
    aggregate_type = event.get("aggregate_type") or "WALLET"

    return {
        "event_id": event_id,
        "event_type": event_type,

        "aggregate_id": aggregate_id,
        "aggregate_type": aggregate_type,

        "payload": event,
        "created_at": time.time()
    }
