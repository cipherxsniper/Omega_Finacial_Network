import uuid

def require_uuid(v, field):
    try:
        uuid.UUID(str(v))
    except:
        raise ValueError(f"[OMEGA GUARD] {field} must be UUID4: {v}")

def normalize_event(event):
    require_uuid(event.get("event_id"), "event_id")
    require_uuid(event.get("aggregate_id"), "aggregate_id")

    if not event.get("event_type"):
        raise ValueError("event_type missing")

    if "payload" not in event:
        event["payload"] = {}

    if not isinstance(event["payload"], dict):
        raise ValueError("payload must be dict")

    return event
