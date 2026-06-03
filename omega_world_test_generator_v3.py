import uuid
import random
from omega_runtime_safety_v3 import validate_event

ACCOUNTS = ["TREASURY", "MERCHANT", "WALLET"]
DIRECTIONS = ["DEBIT", "CREDIT"]

def generate_event():

    raw = {
        "event_id": uuid.uuid4(),
        "aggregate_id": uuid.uuid4(),
        "type": "LEDGER_POST",
        "account_type": random.choice(ACCOUNTS),
        "account_id": uuid.uuid4(),
        "direction": random.choice(DIRECTIONS),
        "amount": round(random.uniform(1, 10000), 2),
        "currency": "USD",
        "payload": {"source": "WORLD_TEST_V3"}
    }

    # 🔥 CRITICAL: normalize BEFORE ANY SYSTEM TOUCHES IT
    return validate_event(raw)
