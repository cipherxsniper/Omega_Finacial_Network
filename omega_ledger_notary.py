import hashlib
import json
from datetime import datetime


def sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class LedgerNotary:
    """
    Cryptographic signing authority for ledger snapshots
    (deterministic, no external deps)
    """

    def __init__(self, authority_id="OMEGA_NOTARY_ROOT"):
        self.authority_id = authority_id

    def sign_snapshot(self, snapshot: dict):
        payload = json.dumps(snapshot, sort_keys=True)
        signature = sha256(payload + self.authority_id)

        return {
            "snapshot": snapshot,
            "signature": signature,
            "authority": self.authority_id,
            "timestamp": datetime.utcnow().isoformat()
        }


def create_notary():
    return LedgerNotary()
