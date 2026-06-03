from decimal import Decimal, InvalidOperation
from collections import defaultdict


# =========================================================
# 🌊 OMEGA LIQUIDITY ENGINE (CANONICAL PROJECTION LAYER)
# =========================================================
def attach_liquidity(graph):
    """
    Deterministic liquidity projection engine.
    PURE DERIVATION LAYER — NO STATE MUTATION BEYOND GRAPH ENRICHMENT
    """

    net = Decimal("0")

    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))
    exposure = defaultdict(lambda: Decimal("0"))

    accounts = graph.get("accounts") or {}
    currency_map = graph.get("currency_map") or {}

    # -----------------------------------------------------
    # CORE LEDGER REDUCTION PASS (DETERMINISTIC)
    # -----------------------------------------------------
    for acc, bal in accounts.items():
        try:
            bal = Decimal(str(bal))
        except (InvalidOperation, ValueError, TypeError):
            bal = Decimal("0")

        # account aggregation
        by_account[acc] += bal
        net += bal

        # currency aggregation (safe fallback to USD)
        currency = currency_map.get(acc, "USD")
        by_currency[currency] += bal

        # exposure model (absolute systemic risk view)
        exposure[acc] += abs(bal)

    # -----------------------------------------------------
    # SYSTEM HEALTH METRICS (DERIVED ONLY)
    # -----------------------------------------------------
    total_liabilities = graph.get("total_liabilities")

    reserve_ratio = None
    try:
        if total_liabilities is not None:
            total_liabilities = Decimal(str(total_liabilities))
            if total_liabilities != 0:
                reserve_ratio = net / total_liabilities
    except Exception:
        reserve_ratio = None

    # -----------------------------------------------------
    # LIQUIDITY VIEW CONTRACT (FINAL OUTPUT OBJECT)
    # -----------------------------------------------------
    liquidity_view = {
        "total_system_liquidity": net,
        "net_by_account": dict(by_account),
        "net_by_currency": dict(by_currency),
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

    # attach to graph (only enrichment allowed)
    graph["liquidity"] = liquidity_view

    return graph
