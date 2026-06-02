from decimal import Decimal
from collections import defaultdict

# =========================================================
# 🌊 OMEGA LIQUIDITY PROJECTION ENGINE (CANONICAL LAYER)
# Derived-only state (NO MUTATIONS)
# =========================================================

def compute_liquidity(graph):
    net = Decimal("0")

    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))
    exposure = defaultdict(lambda: Decimal("0"))

    accounts = graph.get("accounts", {})

    # -----------------------------
    # CORE LEDGER REDUCTION PASS
    # -----------------------------
    for acc, bal in accounts.items():
        bal = Decimal(str(bal))

        by_account[acc] += bal
        net += bal

        # Safe currency mapping fallback
        currency = graph.get("currency_map", {}).get(acc, "USD")
        by_currency[currency] += bal

        # Exposure (risk magnitude, not direction)
        exposure[acc] += abs(bal)

    # -----------------------------
    # SYSTEM HEALTH METRICS
    # -----------------------------
    total_liabilities = graph.get("total_liabilities", Decimal("0"))

    reserve_ratio = None
    try:
        if total_liabilities and total_liabilities != 0:
            reserve_ratio = net / Decimal(str(total_liabilities))
    except Exception:
        reserve_ratio = None

    # -----------------------------
    # LIQUIDITY VIEW (IMMUTABLE OUTPUT)
    # -----------------------------
    liquidity_view = {
        "total_system_liquidity": net,
        "net_by_currency": dict(by_currency),
        "net_by_account": dict(by_account),
        "net_exposure_by_account": dict(exposure),
        "settlement_pressure": {
            "negative_accounts": [
                acc for acc, bal in by_account.items()
                if bal < 0
            ],
            "high_exposure_accounts": [
                acc for acc, bal in exposure.items()
                if abs(bal) > Decimal("1000000")
            ]
        },
        "reserve_ratio": reserve_ratio
    }

    return liquidity_view
