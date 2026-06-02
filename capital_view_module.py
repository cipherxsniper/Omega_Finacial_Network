from decimal import Decimal

def build_capital_view(accounts, CAPITAL_ANCHOR):
    """
    Claude-style deterministic capital distribution layer.
    Distributes anchor across all known accounts.
    """

    keys = list(accounts.keys())

    if not keys:
        return {}

    per_account = CAPITAL_ANCHOR / Decimal(len(keys))

    return {
        k: per_account for k in keys
    }
