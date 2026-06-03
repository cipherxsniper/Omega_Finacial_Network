import uuid
import json

VALID_ACCOUNT_TYPES = {"TREASURY", "MERCHANT", "WALLET"}

VALID_DIRECTIONS = {"DEBIT", "CREDIT"}

def ensure_uuid(v):
    if v is None:
        return str(uuid.uuid4())
    try:
        return str(uuid.UUID(str(v)))
    except:
        return str(uuid.uuid4())

def normalize_account_type(v):
    if v in VALID_ACCOUNT_TYPES:
        return v
    return "UNKNOWN"

def normalize_direction(v):
    if v in VALID_DIRECTIONS:
        return v
    return "DEBIT"

def safe(v):
    if isinstance(v, dict) or isinstance(v, list):
        return json.dumps(v)
    return v
