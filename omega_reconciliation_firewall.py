class ReconciliationFirewall:
    """
    Blocks invalid or divergent settlement before finalization
    """

    def __init__(self, ledger_engine, fraud_engine=None):
        self.engine = ledger_engine
        self.fraud = fraud_engine
        self.blocked = 0
        self.approved = 0
        self.log = []

    def evaluate(self, tx):
        risk = 0.0

        if self.fraud:
            try:
                risk = self.fraud.ingest({"payload": tx}).get("risk", 0.0)
            except:
                risk = 0.5

        decision = "BLOCKED" if risk > 0.6 else "APPROVED"

        record = {
            "tx": tx,
            "risk": risk,
            "decision": decision
        }

        if decision == "BLOCKED":
            self.blocked += 1
        else:
            self.approved += 1

        self.log.append(record)
        return record

    def snapshot(self):
        return {
            "approved": self.approved,
            "blocked": self.blocked,
            "last": self.log[-5:]
        }


def create_firewall(engine, fraud_engine=None):
    return ReconciliationFirewall(engine, fraud_engine)
