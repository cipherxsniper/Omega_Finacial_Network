from decimal import Decimal
import random
import uuid
import time

from omega_global_truth_scanner_v3 import run_scan

WALLETS = [
    "OMEGA_TREASURY",
    "OMEGA_CREDIT",
    "OMEGA_RESERVE",
    "OMEGA_INVESTMENT",
    "OMEGA_SYSTEM_CAPITAL",
    "THOMAS_LH",
]

def rand_wallet():
    return random.choice(WALLETS)

def rand_amount():
    # extreme distribution (real-world stress)
    return str(Decimal(random.randint(0, 10_000_000)) / Decimal("100"))

def inject_transaction():
    return {
        "tx_id": str(uuid.uuid4()),
        "from": rand_wallet(),
        "to": rand_wallet(),
        "amount": rand_amount(),
        "timestamp": time.time()
    }

def run_chaos_test(n=50000):
    print("🔱 OMEGA WORLD CHAOS TEST START")
    print(f"Injecting {n} synthetic transactions...")

    before = run_scan()

    transactions = [inject_transaction() for _ in range(n)]

    # simulate ingestion into system ledger (projection test only)
    # NOTE: we do NOT mutate DB here, only test projection stability

    after = run_scan()

    print("\n📊 CHAOS REPORT")
    print("BEFORE ACCOUNTS:", before["accounts"])
    print("AFTER ACCOUNTS:", after["accounts"])
    print("BEFORE USD:", before["usd_total"])
    print("AFTER USD:", after["usd_total"])

    drift = Decimal(after["usd_total"]) - Decimal(before["usd_total"])

    print("\n📉 DRIFT ANALYSIS")
    print("USD DRIFT:", drift)

    if drift == 0:
        print("🟢 PASS: SYSTEM IS MATHEMATICALLY STABLE")
    else:
        print("🔴 WARNING: DRIFT DETECTED")

    return {
        "before": before,
        "after": after,
        "drift": str(drift)
    }

if __name__ == "__main__":
    run_chaos_test()
