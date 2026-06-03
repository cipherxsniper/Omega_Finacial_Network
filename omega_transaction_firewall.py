import time
import hashlib
import json


def _hash(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


# =========================================================
# 🔱 REAL-TIME TRANSACTION FIREWALL
# =========================================================

class TransactionFirewall:
    def __init__(self, fraud_engine, policy_engine, ledger):
        self.fraud = fraud_engine
        self.policy = policy_engine
        self.ledger = ledger

        self.block_log = []
        self.approve_log = []

    # -----------------------------------------------------
    # ⚡ MAIN GATE FUNCTION
    # -----------------------------------------------------
    def evaluate(self, tx):
        """
        RETURNS:
        - APPROVED → executes transaction
        - BLOCKED → rejected
        """

        identity_risk = self._get_identity_risk(tx)

        policy_result = self.policy.execute(tx)

        fraud_score = identity_risk

        decision_score = fraud_score

        # RULE SET (DETERMINISTIC)
        if policy_result["status"] != "ACCEPTED":
            decision = "BLOCKED_POLICY"
        elif decision_score > 0.7:
            decision = "BLOCKED_RISK"
        else:
            decision = "APPROVED"

        event = {
            "tx": tx,
            "risk": decision_score,
            "policy": policy_result["status"],
            "decision": decision,
            "timestamp": time.time(),
            "hash": _hash(tx)
        }

        if decision.startswith("BLOCKED"):
            self.block_log.append(event)
            return event

        # EXECUTE SAFE TX
        self._execute(tx)

        self.approve_log.append(event)

        return event

    # -----------------------------------------------------
    # 🧠 FRAUD SCORE RESOLUTION
    # -----------------------------------------------------
    def _get_identity_risk(self, tx):
        wallet = (
            tx.get("wallet")
            or tx.get("from")
            or tx.get("to")
        )

        identity = self.fraud.identity.resolve_identity(wallet)

        return self.fraud.identity_risk.get(identity, 0.0)

    # -----------------------------------------------------
    # 💰 EXECUTION LAYER
    # -----------------------------------------------------
    def _execute(self, tx):
        t = tx["type"]

        if t == "CREDIT":
            self.ledger.credit(tx["wallet"], tx["amount"])

        elif t == "DEBIT":
            self.ledger.debit(tx["wallet"], tx["amount"])

        elif t == "TRANSFER":
            self.ledger.transfer(tx["from"], tx["to"], tx["amount"])

    # -----------------------------------------------------
    # 📊 FIREWALL SNAPSHOT
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "approved": len(self.approve_log),
            "blocked": len(self.block_log),
            "last_decisions": self.block_log[-5:]
        }


def create_firewall(fraud_engine, policy_engine, ledger):
    return TransactionFirewall(fraud_engine, policy_engine, ledger)
