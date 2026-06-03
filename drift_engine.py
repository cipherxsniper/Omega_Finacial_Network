from decimal import Decimal

def compute_drift(bank, ledger):
    """
    Deterministic drift vector engine.
    """

    all_keys = set(bank.keys()) | set(ledger.keys())

    drift = {}

    for k in all_keys:
        b = bank.get(k, Decimal("0"))
        l = ledger.get(k, Decimal("0"))

        drift[k] = {
            "bank_delta": b,
            "ledger_delta": l,
            "diff": b - l
        }

    return drift
