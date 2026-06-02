from omega_core.runtime import create_sink
from omega_global_truth_scanner_v3 import run_scan
from omega_transaction_engine import create_transaction_engine

def run():
    sink = create_sink()
    engine = create_transaction_engine(sink)

    before = run_scan()

    # TEST TRANSACTIONS
    engine.credit("OMEGA_TREASURY", "1000")
    engine.debit("OMEGA_CREDIT", "250")
    engine.transfer("OMEGA_TREASURY", "OMEGA_RESERVE", "500")

    after = run_scan()

    print("BEFORE:", before["usd_total"])
    print("AFTER:", after["usd_total"])
    print("ACCOUNTS:", after["accounts"])

    print("✔ TX ENGINE ONLINE")

if __name__ == "__main__":
    run()
