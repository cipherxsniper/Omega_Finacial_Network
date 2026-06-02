from decimal import Decimal
from collections import defaultdict


def attach_liquidity(graph):
    net = Decimal("0")

    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))

    accounts = graph.get("accounts", {})

    for acc, bal in accounts.items():
        bal = Decimal(str(bal))

        by_account[acc] += bal
        net += bal

        currency = graph.get("currency_map", {}).get(acc, "USD")
        by_currency[currency] += bal

    graph["liquidity"] = {
        "total_system_liquidity": net,
        "net_by_account": dict(by_account),
        "net_by_currency": dict(by_currency),
    }

    return graph
