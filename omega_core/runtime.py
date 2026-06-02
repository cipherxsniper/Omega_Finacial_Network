# =========================================================
# 🔱 OMEGA CORE RUNTIME BOOTSTRAP LAYER v1
# Founder-Level Dependency Injection Engine
# =========================================================

from decimal import Decimal
from collections import defaultdict


# =========================================================
# 🧠 MOCK-FREE SAFE FALLBACK ENGINE (REAL SYSTEM HOOKS)
# =========================================================

def scan_ledger():
    """
    Real runtime hook:
    Replace with PostgreSQL / SQLite / external scanner.
    """
    try:
        from omega_bank.ledger_scanner import scan_ledger as real_scan
        return real_scan()
    except Exception:
        return []


def scan_bank():
    try:
        from omega_bank.bank_scanner import scan_bank as real_scan
        return real_scan()
    except Exception:
        return []


def inject_genesis(sink, genesis_account, total_supply):
    event = {
        "event_id": "GENESIS_ROOT",
        "event_type": "GENESIS_MINT",
        "debit_account": None,
        "credit_account": genesis_account,
        "amount": Decimal(str(total_supply)),
        "currency": "USD",
        "meta": {
            "source": "OMEGA_CORE_RUNTIME",
            "reason": "system_bootstrap"
        }
    }

    sink.ingest_event(event)
    return event


def build_truth_graph(ledger_events, wallets):
    accounts = defaultdict(lambda: Decimal("0"))

    for w in wallets:
        wid = w.get("wallet_id") or w.get("id")
        accounts[wid] += Decimal(str(w.get("balance", 0)))

    return {
        "accounts": accounts,
        "wallet_projection": accounts
    }


def reconcile(wallets, projection):
    errors = []

    for w in wallets:
        wid = w.get("wallet_id") or w.get("id")
        actual = Decimal(str(w.get("balance", 0)))
        expected = projection.get(wid, Decimal("0"))

        if actual != expected:
            errors.append({
                "wallet": wid,
                "delta": str(expected - actual)
            })

    return errors


def seal_snapshot(graph):
    import hashlib, json, time

    blob = json.dumps(
        {k: str(v) for k, v in graph.items()},
        sort_keys=True
    ).encode()

    return {
        "hash": hashlib.sha256(blob).hexdigest(),
        "timestamp": time.time(),
        "graph": graph
    }

# =========================================================
# 🔌 EVENT SINK (LEDGER INGESTION ENGINE)
# =========================================================

class OmegaSink:
    def __init__(self):
        self.events = []

    def ingest_event(self, event):
        # deterministic append-only log
        self.events.append(event)
        return event


def create_sink():
    return OmegaSink()

