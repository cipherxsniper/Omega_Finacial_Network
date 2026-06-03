import uuid
import json

VALID_ACCOUNT_TYPES = {"TREASURY", "MERCHANT", "WALLET"}
VALID_DIRECTIONS = {"DEBIT", "CREDIT"}

def ensure_uuid(v):
    try:
        if v is None:
            return str(uuid.uuid4())
        return str(uuid.UUID(str(v)))
    except:
        return str(uuid.uuid4())

def normalize_account_type(v):
    return v if v in VALID_ACCOUNT_TYPES else "UNKNOWN"

def normalize_direction(v):
    return v if v in VALID_DIRECTIONS else "DEBIT"

def safe(v):
    if isinstance(v, dict) or isinstance(v, list):
        return json.dumps(v)
    return v

def validate_event(event: dict):

    if not isinstance(event, dict):
        raise ValueError("EVENT_NOT_DICT")

    event["event_id"] = ensure_uuid(event.get("event_id"))
    event["aggregate_id"] = ensure_uuid(event.get("aggregate_id"))

    event["account_type"] = normalize_account_type(event.get("account_type"))
    event["direction"] = normalize_direction(event.get("direction"))

    if "amount" in event and event["amount"] is None:
        event["amount"] = 0

    return event
