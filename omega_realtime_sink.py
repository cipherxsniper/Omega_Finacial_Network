from decimal import Decimal
import json
import time
from collections import defaultdict
from omega_truth_contract_kernel import build_truth_graph, seal_snapshot
from liquidity_engine import compute_liquidity


# =========================================================
# 🌊 REAL-TIME SINK LAYER (OMEGA FINANCIAL BUS)
# =========================================================

class OmegaRealtimeSink:

    def __init__(self):
        self.ledger_events = []
        self.wallets = []
        self.graph = None

    # -----------------------------
    # EVENT INGESTION
    # -----------------------------
    def ingest_event(self, event):
        self.ledger_events.append(event)

    def ingest_wallet(self, wallet):
        self.wallets.append(wallet)

    # -----------------------------
    # FULL REBUILD PIPELINE
    # -----------------------------
    def rebuild_graph(self):
        self.graph = build_truth_graph(self.ledger_events, self.wallets)

        # attach liquidity projection
        self.graph = compute_liquidity(self.graph)

        return self.graph

    # -----------------------------
    # SNAPSHOT ENGINE
    # -----------------------------
    def snapshot(self):
        if not self.graph:
            self.rebuild_graph()

        return seal_snapshot(self.graph)

    # -----------------------------
    # REAL-TIME LOOP (OPTIONAL)
    # -----------------------------
    def run_loop(self, interval=5):
        while True:
            self.rebuild_graph()
            snap = self.snapshot()

            print("🔱 LIVE SNAPSHOT:", snap["hash"])

            time.sleep(interval)


# =========================================================
# 🚀 CLI ENTRY
# =========================================================
if __name__ == "__main__":
    sink = OmegaRealtimeSink()

    # bootstrap from scanners if available
    try:
        from truth_scanner import scan_ledger, scan_bank
        sink.ledger_events = scan_ledger()
        sink.wallets = scan_bank()
    except Exception as e:
        print("⚠️ bootstrap fallback:", e)

    graph = sink.rebuild_graph()

    print("\n── INITIAL GRAPH BUILT ──")
    print("Accounts:", len(graph["accounts"]))

    snap = sink.snapshot()
    print("📸 SNAPSHOT:", snap["hash"])
