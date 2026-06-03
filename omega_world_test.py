import threading
import time
import uuid
import random
from omega_event_router import route_event

STOP = False

def ledger_flood():
    while not STOP:
        event = {
            "type": "LEDGER_POST",
            "event_id": str(uuid.uuid4()),
            "amount": random.randint(1,500),
            "account_id": "TREASURY",
            "account_type": "TREASURY",
            "direction": "CREDIT",
            "currency": "USD"
        }
        try:
            route_event(event)
        except Exception as e:
            print("[LEDGER FAIL]", e)
        time.sleep(0.05)

def webhook_flood():
    while not STOP:
        event = {
            "type": "SWIPE_AUTH_CAPTURE",
            "event_id": str(uuid.uuid4()),
            "amount": random.randint(10,1000),
            "merchant": "TEST_MERCHANT"
        }
        try:
            route_event(event)
        except Exception as e:
            print("[WEBHOOK FAIL]", e)
        time.sleep(0.05)

def run():
    global STOP

    print("🔱 OMEGA WORLD TEST STARTING (5 MIN REAL LOAD)")

    threads = [
        threading.Thread(target=ledger_flood),
        threading.Thread(target=webhook_flood),
    ]

    for t in threads:
        t.start()

    time.sleep(300)

    STOP = True

    for t in threads:
        t.join()

    print("🔱 WORLD TEST COMPLETE")

if __name__ == "__main__":
    run()
