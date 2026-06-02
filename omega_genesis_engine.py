from decimal import Decimal
import time
import hashlib

# =========================================================
# 🔱 GENESIS EVENT INJECTOR (SYSTEM BOOTSTRAP CORE)
# =========================================================
def inject_genesis(sink, genesis_account, total_supply):
    event = {
        "event_id": "GENESIS_ROOT",
        "event_type": "GENESIS_MINT",
        "timestamp": str(time.time()),
        "debit_account": None,
        "credit_account": genesis_account,
        "amount": Decimal(str(total_supply)),
        "currency": "USD",
        "meta": {
            "source": "OMEGA_CTC_v1",
            "reason": "system_bootstrap",
            "trace_id": "GENESIS"
        },
        "hash": hashlib.sha256(b"GENESIS").hexdigest(),
        "prev_hash": None
    }

    return sink.ingest_event(event)
