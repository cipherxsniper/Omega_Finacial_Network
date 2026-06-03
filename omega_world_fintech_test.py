import uuid
import random
import time
from omega_event_bus import publish
from omega_safety import ensure_uuid, normalize_account_type, normalize_direction

ACCOUNTS = ["TREASURY", "MERCHANT", "WALLET"]

def generate_event():

    return {
        "event_id": str(uuid.uuid4()),
        "aggregate_id": str(uuid.uuid4()),
        "type": "LEDGER_POST",
        "account_type": random.choice(ACCOUNTS),
        "account_id": str(uuid.uuid4()),
        "direction": random.choice(["DEBIT", "CREDIT"]),
        "amount": round(random.uniform(1, 5000), 2),
        "currency": "USD",
        "payload": {"raw": "world_test"}
    }

def run():

    print("🔱 OMEGA WORLD TEST START (5 MIN STRESS SIMULATION)")

    start = time.time()

    while time.time() - start < 300:  # 5 minutes

        event = generate_event()

        try:
            publish(event)
        except Exception as e:
            print("[FAIL SAFE CAPTURE]", str(e))

        time.sleep(0.05)

    print("🔱 WORLD TEST COMPLETE")

if __name__ == "__main__":
    run()
