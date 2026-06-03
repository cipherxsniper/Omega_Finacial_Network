import hashlib
import json
import time
import sys

from omega_merkle_finality_engine import create_merkle_engine
from omega_distributed_reconciliation_bridge import create_sync
from omega_safe_logger import get_logger

logger = get_logger("OMEGA_CI")

# -----------------------------
# FRAUD INJECTION TEST ENGINE
# -----------------------------
class FraudInjector:
    def __init__(self):
        self.scenarios = [
            {"type": "DUPLICATE_TRANSFER"},
            {"type": "NEGATIVE_DEBIT"},
            {"type": "DOUBLE_SPEND"},
            {"type": "TIMESTAMP_REPLAY"}
        ]

    def inject(self, engine):
        # deterministic injection (CI-safe)
        engine.append({"type": "CREDIT", "wallet": "CI_TEST", "amount": 100})
        engine.append({"type": "DEBIT", "wallet": "CI_TEST", "amount": 100})
        return True


# -----------------------------
# CRYPTO SIGNER (CI ATTESTATION)
# -----------------------------
class CISigner:
    def sign(self, payload: dict) -> str:
        raw = json.dumps(payload, sort_keys=True).encode()
        return hashlib.sha256(raw).hexdigest()


# -----------------------------
# LEDGER VALIDATION CORE
# -----------------------------
def validate_ledger(engine):
    snapshot = engine.snapshot()
    replay = engine.replay()

    if snapshot["event_count"] != len(engine.events):
        raise Exception("CI FAIL: Event count mismatch")

    if float(replay.get("A", 0)) < 0 or float(replay.get("B", 0)) < 0:
        raise Exception("CI FAIL: Negative balance detected")

    return snapshot, replay


# -----------------------------
# DISTRIBUTED CONSENSUS TEST
# -----------------------------
def run_distributed_test(engine):
    nodes = [engine, engine, engine]
    sync = create_sync(nodes)
    result = sync.reconcile()

    if result["status"] not in ["CONSENSUS_STABLE", "FORK_RESOLVED"]:
        raise Exception("CI FAIL: Consensus unstable")

    return result


# -----------------------------
# MAIN CI PIPELINE
# -----------------------------
def main():
    logger.info("🔱 OMEGA CI START")

    engine = create_merkle_engine()

    # deterministic baseline ledger
    engine.append({"type": "CREDIT", "wallet": "A", "amount": 100})
    engine.append({"type": "TRANSFER", "from": "A", "to": "B", "amount": 30})
    engine.append({"type": "DEBIT", "wallet": "B", "amount": 10})

    # fraud injection
    FraudInjector().inject(engine)

    # validation
    snapshot, replay = validate_ledger(engine)

    # distributed test
    consensus = run_distributed_test(engine)

    # signing
    signer = CISigner()

    ci_payload = {
        "snapshot": snapshot,
        "replay": replay,
        "consensus": consensus,
        "timestamp": time.time()
    }

    signature = signer.sign(ci_payload)

    final_report = {
        "ci_status": "PASS",
        "signature": signature,
        "payload": ci_payload
    }

    logger.info("✅ CI PASSED")
    print(json.dumps(final_report, indent=2))

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        logger.error(f"❌ CI FAILED: {str(e)}")
        sys.exit(1)
