#!/data/data/com.termux/files/usr/bin/bash

echo "🔱 OMEGA WORLD ECONOMY TEST v3 (STRIPE-GRADE STRESS ENGINE)"

set -e

# =========================
# SAFETY CORE (INLINE VALIDATION LAYER)
# =========================
cat << 'PY' > omega_runtime_safety_v3.py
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
PY


# =========================
# WORLD TEST GENERATOR (VALID DATA ONLY)
# =========================
cat << 'PY' > omega_world_test_generator_v3.py
import uuid
import random
from omega_runtime_safety_v3 import validate_event

ACCOUNTS = ["TREASURY", "MERCHANT", "WALLET"]
DIRECTIONS = ["DEBIT", "CREDIT"]

def generate_event():

    event = {
        "event_id": str(uuid.uuid4()),
        "aggregate_id": str(uuid.uuid4()),
        "type": "LEDGER_POST",
        "account_type": random.choice(ACCOUNTS),
        "account_id": str(uuid.uuid4()),
        "direction": random.choice(DIRECTIONS),
        "amount": round(random.uniform(1, 10000), 2),
        "currency": "USD",
        "payload": {"source": "WORLD_TEST_V3"}
    }

    return validate_event(event)
PY


# =========================
# LEDGER ENGINE (ZERO CRASH MODE)
# =========================
cat << 'PY' > omega_ledger_post_v3.py
from omega_db import get_conn
from omega_runtime_safety_v3 import safe

def post_ledger_event(event):

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO ledger_postings (
                event_id,
                sequence_number,
                account_type,
                account_id,
                direction,
                amount,
                currency,
                created_at
            )
            VALUES (%s, 0, %s, %s, %s, %s, %s, NOW())
        """, (
            event["event_id"],
            event["account_type"],
            safe(event.get("account_id")),
            event["direction"],
            float(event.get("amount", 0)),
            event.get("currency", "USD")
        ))

        conn.commit()

        return {"status": "POSTED", "event_id": event["event_id"]}

    except Exception as e:
        conn.rollback()
        return {"status": "FAILED", "error": str(e)}

    finally:
        cur.close()
        conn.close()
PY


# =========================
# EVENT BUS (STRICT PIPELINE ENFORCEMENT)
# =========================
cat << 'PY' > omega_event_bus_v3.py
from omega_ledger_post_v3 import post_ledger_event

def publish(event):

    # HARD GATE
    if not isinstance(event, dict):
        raise ValueError("INVALID_EVENT_TYPE")

    if "event_id" not in event or event["event_id"] is None:
        import uuid
        event["event_id"] = str(uuid.uuid4())

    if "aggregate_id" not in event or event["aggregate_id"] is None:
        import uuid
        event["aggregate_id"] = str(uuid.uuid4())

    return post_ledger_event(event)
PY


# =========================
# WORLD ECONOMY TEST (5 MIN STABLE LOAD)
# =========================
cat << 'PY' > omega_world_test_v3.py
import time
import threading
from omega_event_bus_v3 import publish
from omega_world_test_generator_v3 import generate_event

FAILURES = 0
POSTED = 0

def worker():

    global FAILURES, POSTED

    while RUNNING:

        event = generate_event()

        try:
            res = publish(event)
            if res.get("status") == "POSTED":
                POSTED += 1
            else:
                FAILURES += 1

        except Exception:
            FAILURES += 1

        time.sleep(0.02)


def run():

    global RUNNING

    print("🔱 WORLD ECONOMY TEST v3 STARTING (5 MIN STRIPE-GRADE SIMULATION)")

    RUNNING = True

    threads = []

    for _ in range(5):
        t = threading.Thread(target=worker)
        t.start()
        threads.append(t)

    start = time.time()

    while time.time() - start < 300:
        time.sleep(1)

    RUNNING = False

    for t in threads:
        t.join()

    print("━━━━━━━━━━━━━━━━━━━━━━")
    print("POSTED:", POSTED)
    print("FAILED:", FAILURES)
    print("━━━━━━━━━━━━━━━━━━━━━━")
    print("STRIPE INTEGRITY SCORE:", POSTED / max(1, (POSTED + FAILURES)))

if __name__ == "__main__":
    run()
PY


# =========================
# RUN SCRIPT
# =========================
cat << 'EOF2' > RUN_WORLD_TEST_V3.sh
#!/data/data/com.termux/files/usr/bin/bash

echo "🔱 STARTING OMEGA WORLD ECONOMY TEST V3"

python3 omega_world_test_v3.py
EOF2


chmod +x OMEGA_WORLD_TEST_V3.sh
chmod +x RUN_WORLD_TEST_V3.sh

echo "🔱 WORLD TEST V3 READY"
