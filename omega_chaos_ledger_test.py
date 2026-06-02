import random
import uuid
import time
from decimal import Decimal
from omega_global_truth_scanner_v3 import run_scan
from omega_core.runtime import create_sink

WALLETS = [
    "OMEGA_TREASURY",
    "OMEGA_CREDIT",
    "OMEGA_RESERVE",
    "OMEGA_INVESTMENT",
    "THOMAS_LH"
]

EVENT_TYPES = ["CREDIT", "DEBIT", "REVERSAL"]


def rand_amount():
    return str(Decimal(random.randint(1, 100000)) / Decimal("100"))


def make_event(wallet):
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": random.choice(EVENT_TYPES),
        "timestamp": time.time(),
        "wallet_id": wallet,
        "amount": rand_amount(),
        "currency": "USD",
        "meta": {
            "source": "CHAOS_TEST",
            "trace": str(uuid.uuid4())
        }
    }


def run_chaos_test(tx_count=1000):
    sink = create_sink()

    print("🔱 OMEGA CHAOS TEST START")
    print(f"Injecting {tx_count} transactions...")

    # snapshot BEFORE
    before = run_scan()

    # inject chaos
    for _ in range(tx_count):
        wallet = random.choice(WALLETS)
        event = make_event(wallet)

        try:
            sink.ingest_event(event)
        except Exception as e:
            print("⚠️ ingest failed:", e)

    time.sleep(1)

    # snapshot AFTER
    after = run_scan()

    print("\n🔱 CHAOS TEST COMPLETE")
    print("BEFORE ACCOUNTS:", before["accounts"])
    print("AFTER ACCOUNTS:", after["accounts"])
    print("BEFORE USD:", before["usd_total"])
    print("AFTER USD:", after["usd_total"])

    # drift check
    drift = Decimal(after["usd_total"]) - Decimal(before["usd_total"])

    print("\n📊 DRIFT RESULT:")
    print("USD DRIFT:", str(drift))

    if drift == 0:
        print("🟢 PASS: FULL LEDGER CONSISTENCY")
    else:
        print("🔴 WARNING: DRIFT DETECTED")


if __name__ == "__main__":
    run_chaos_test(1000)
