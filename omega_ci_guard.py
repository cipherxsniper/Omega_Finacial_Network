import hashlib
import json

def compute_ci_hash(snapshot, events):
    payload = {
        "merkle_root": snapshot.get("merkle_root"),
        "event_count": snapshot.get("event_count"),
        "head_hash": snapshot.get("head_hash"),
        "events": len(events)
    }

    raw = json.dumps(payload, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def verify_ci(snapshot, events, signature):
    ci_hash = compute_ci_hash(snapshot, events)

    if not signature or len(signature) < 10:
        raise Exception("Invalid CI signature")

    return True
