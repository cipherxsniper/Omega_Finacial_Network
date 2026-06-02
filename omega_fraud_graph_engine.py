from collections import defaultdict
import hashlib
import time
import json


def _hash(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


# =========================================================
# 🔱 FRAUD GRAPH + ANOMALY DETECTION ENGINE
# =========================================================

class FraudGraphEngine:
    def __init__(self, identity_engine):
        self.identity = identity_engine

        # wallet -> event history
        self.wallet_events = defaultdict(list)

        # identity risk scores
        self.identity_risk = defaultdict(float)

        # anomaly edges (behavior graph)
        self.anomaly_graph = defaultdict(list)

    # -----------------------------------------------------
    # 🧾 INGEST LEDGER EVENT
    # -----------------------------------------------------
    def ingest(self, event):
        wallet = self._extract_wallet(event)

        if not wallet:
            return

        self.wallet_events[wallet].append(event)

        self._evaluate(wallet)

    # -----------------------------------------------------
    # 🔍 WALLET EXTRACTION (GENERIC EVENT SAFE)
    # -----------------------------------------------------
    def _extract_wallet(self, event):
        payload = event.get("payload", {})

        return (
            payload.get("wallet")
            or payload.get("from")
            or payload.get("to")
        )

    # -----------------------------------------------------
    # 🧠 ANOMALY SCORE ENGINE
    # -----------------------------------------------------
    def _evaluate(self, wallet):
        identity = self.identity.resolve_identity(wallet)

        events = self.wallet_events[wallet]

        score = 0.0

        # RULE 1: high frequency activity spike
        if len(events) > 50:
            score += 0.3

        # RULE 2: identity unbound risk
        if identity == "UNBOUND":
            score += 0.5

        # RULE 3: large transfer pattern detection
        for e in events[-10:]:
            try:
                amt = float(e.get("payload", {}).get("amount", 0))
                if amt > 1000000:
                    score += 0.2
            except:
                pass

        # clamp risk score
        score = min(score, 1.0)

        self.identity_risk[identity] = score

        if score > 0.7:
            self.anomaly_graph[identity].append({
                "wallet": wallet,
                "risk": score,
                "timestamp": time.time()
            })

    # -----------------------------------------------------
    # 📊 GLOBAL FRAUD VIEW
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "identity_risk_scores": dict(self.identity_risk),
            "anomaly_edges": dict(self.anomaly_graph),
            "wallet_population": len(self.wallet_events)
        }


def create_fraud_engine(identity_engine):
    return FraudGraphEngine(identity_engine)
