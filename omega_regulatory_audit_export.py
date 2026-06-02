import csv
import json
import hashlib
from datetime import datetime


def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _get_ledger_state(ledger):
    # Compatibility-safe abstraction layer
    if hasattr(ledger, "store"):
        return ledger.store
    if hasattr(ledger, "state"):
        return ledger.state
    return {}


def build_audit_chain(events):
    chain = []
    prev_hash = "GENESIS"

    for i, ev in enumerate(events or []):
        payload = json.dumps(ev, sort_keys=True, default=str)
        block = f"{prev_hash}:{payload}"
        h = _sha256(block)

        chain.append({
            "index": i,
            "event": ev,
            "hash": h,
            "prev_hash": prev_hash,
            "timestamp": datetime.utcnow().isoformat()
        })

        prev_hash = h

    return chain


def export_csv(ledger, path="omega_audit_export.csv"):
    state = _get_ledger_state(ledger)

    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wallet", "balance"])

        for k, v in state.items():
            w.writerow([k, v])

    return path


def export_json(ledger, events, path="omega_audit_export.json"):
    data = {
        "timestamp": datetime.utcnow().isoformat(),
        "state": _get_ledger_state(ledger),
        "chain": build_audit_chain(events),
        "chain_length": len(events or [])
    }

    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)

    return path


def export_full_audit(ledger, events):
    csv_path = export_csv(ledger)
    json_path = export_json(ledger, events)

    chain = build_audit_chain(events)

    return {
        "csv_export": csv_path,
        "json_export": json_path,
        "chain_length": len(chain),
        "head_hash": chain[-1]["hash"] if chain else None,
        "status": "REGULATORY_AUDIT_READY"
    }
