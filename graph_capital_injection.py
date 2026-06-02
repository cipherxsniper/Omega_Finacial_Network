def inject_capital_view(graph, bank, ledger, build_capital_view, CAPITAL_ANCHOR):
    """
    Adds capital_view into OmegaStateGraph deterministically.
    """

    capital_view = build_capital_view({**bank, **ledger}, CAPITAL_ANCHOR)

    graph["capital_view"] = {
        k: str(v) for k, v in capital_view.items()
    }

    return graph
