from omega_event_bus import publish
import uuid
import time
import threading

def make_event(i):
    return {
        "event_id": str(uuid.uuid4()),
        "type": "LEDGER_POST",
        "aggregate_id": str(uuid.uuid4()),
        "aggregate_type": "WALLET",
        "payload": {
            "account_type": "TREASURY",
            "account_id": "WALLET_MAIN",
            "direction": "CREDIT",
            "amount": 100 + i,
            "currency": "USD"
        },
        "timestamp": time.time()
    }

def run():
    print("🌍 OMEGA WORLD TEST (5 MIN STRIPE-GRADE LOAD)")

    threads = []

    def worker(i):
        for _ in range(50):
            try:
                publish(make_event(i))
            except Exception as e:
                print("[FAIL]", e)

    for i in range(10):
        t = threading.Thread(target=worker, args=(i,))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    print("✅ WORLD TEST COMPLETE")

run()
