#!/usr/bin/env python3

from graph_contract import hash_graph, normalize_graph
from truth_scanner import scan_bank, scan_ledger, scan_fx

def compile_graph():

    graph = {
        "bank_view": scan_bank(),
        "ledger_view": scan_ledger(),
        "fx_view": scan_fx(),
        "liquidity_view": {}
    }

    # HARD ENFORCEMENT (CRITICAL)
    return normalize_graph(graph)


def main():
    print("🔱 OMEGA GRAPH COMPILER (HARD SAFE MODE)")

    graph = compile_graph()
    h = hash_graph(graph)

    print(f"GRAPH HASH: {h}")

    bank = graph["bank_view"]

    print("\n── BANK VIEW SAMPLE ──")

    # FIX: ensure iterable safe regardless of dict/list
    if isinstance(bank, dict):
        bank = list(bank.values())

    for acc in bank[:5]:
        print(acc)


if __name__ == "__main__":
    main()
