from graph_contract import hash_graph, normalize_graph
from truth_scanner import scan_bank, scan_ledger, scan_fx
import json

def compile_graph():
    return {
        "bank_view": scan_bank(),
        "ledger_view": scan_ledger(),
        "fx_view": scan_fx(),
        "liquidity_view": {}
    }


def main():
    print("🔱 OMEGA AUDIT-GRADE ENGINE")

    graph = normalize_graph(compile_graph())

    h = hash_graph(graph)

    print(f"GRAPH HASH: {h}")

    snapshot_file = "audit_snapshot.json"

    # SAFE OUTPUT (ALREADY SANITIZED)
    with open(snapshot_file, "w") as f:
        json.dump(graph, f, indent=2)

    print(f"SNAPSHOT WRITTEN: {snapshot_file}")


if __name__ == "__main__":
    main()
