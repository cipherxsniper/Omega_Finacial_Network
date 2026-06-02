from decimal import Decimal

def build_capital_view(accounts, capital_anchor):
    """
    Deterministic capital distribution layer (NOT correction).
    """

    keys = list(accounts.keys())

    if not keys:
        return {}

    per_account = capital_anchor / Decimal(len(keys))

    return {k: per_account for k in keys}
