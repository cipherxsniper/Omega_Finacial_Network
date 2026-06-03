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
            import traceback
            traceback.print_exc()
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
