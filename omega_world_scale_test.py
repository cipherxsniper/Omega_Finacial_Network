import time
import uuid
import random
import threading
from omega_event_bus import publish

WALLETS = [
    "TREASURY",
    "INVESTMENT",
    "FOUNDER",
    "MERCHANT_POOL",
    "RESERVE"
]

MERCHANTS = [
    "AMAZON_SIM",
    "SHOPIFY_SIM",
    "STRIPE_MERCHANT",
    "ADYEN_MERCHANT",
    "GLOBAL_RETAIL"
]

def emit_event():
    event = {
        "event_id": str(uuid.uuid4()),
        "type": "WORLD_SCALE_TX",
        "wallet_id": random.choice(WALLETS),
        "merchant": random.choice(MERCHANTS),
        "amount": round(random.uniform(1, 5000), 2),
        "currency": "USD",
        "timestamp": time.time()
    }

    try:
        res = publish(event)
        print(f"[LEDGER OK] {event['wallet_id']} -> ${event['amount']} | {res.get('status')}")
    except Exception as e:
        print(f"[LEDGER FAIL] {str(e)}")

def worker():
    end = time.time() + 300  # 5 minutes

    while time.time() < end:
        emit_event()
        time.sleep(0.05)  # HIGH THROUGHPUT (20 TPS per worker)

def run():
    print("🔱 OMEGA WORLD SCALE STRESS TEST STARTING (5 MIN)")

    threads = []

    # simulate multi-region load (10 workers)
    for i in range(10):
        t = threading.Thread(target=worker)
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    print("🔱 TEST COMPLETE")

if __name__ == "__main__":
    run()
