from decimal import Decimal
import time
import uuid
import hashlib

# =========================================================
# 🔱 OMEGA POLICY + SMART CONTRACT ENGINE
# =========================================================

class PolicyEngine:
    def __init__(self, identity_engine, ledger_engine):
        self.identity = identity_engine
        self.ledger = ledger_engine

        # policy registry (deterministic rules)
        self.policies = []

    # -----------------------------------------------------
    # 🧠 REGISTER POLICY RULE
    # -----------------------------------------------------
    def add_policy(self, policy_fn, name="policy"):
        self.policies.append((name, policy_fn))

    # -----------------------------------------------------
    # 🔐 EXECUTE TRANSACTION WITH POLICY CHECKS
    # -----------------------------------------------------
    def execute(self, tx):
        """
        tx format:
        {
            type: CREDIT | DEBIT | TRANSFER,
            wallet/from/to,
            amount
        }
        """

        # STEP 1: identity resolution
        actor = tx.get("wallet") or tx.get("from")
        identity = self.identity.resolve_identity(actor)

        # STEP 2: run policy checks (pre-execution)
        for name, policy in self.policies:
            ok, reason = policy(identity, tx)
            if not ok:
                return {
                    "status": "REJECTED",
                    "reason": reason,
                    "policy": name,
                    "tx_id": str(uuid.uuid4())
                }

        # STEP 3: apply ledger mutation (deterministic)
        result = self._apply(tx)

        # STEP 4: post-execution hash seal
        result["hash"] = self._hash_result(result)

        return result

    # -----------------------------------------------------
    # 🧾 LEDGER MUTATION CORE
    # -----------------------------------------------------
    def _apply(self, tx):
        t = tx["type"]
        amount = Decimal(str(tx["amount"]))

        if t == "CREDIT":
            self.ledger.credit(tx["wallet"], amount)

        elif t == "DEBIT":
            self.ledger.debit(tx["wallet"], amount)

        elif t == "TRANSFER":
            self.ledger.transfer(tx["from"], tx["to"], amount)

        return {
            "status": "ACCEPTED",
            "tx": tx,
            "timestamp": time.time()
        }

    # -----------------------------------------------------
    # 🔐 RESULT HASH (IMMUTABILITY GUARANTEE)
    # -----------------------------------------------------
    def _hash_result(self, result):
        return hashlib.sha256(str(result).encode()).hexdigest()


# =========================================================
# 🧠 DEFAULT POLICY SET (REAL WORLD FINANCIAL RULES)
# =========================================================

def no_negative_transfer(identity, tx):
    if tx.get("amount", 0) <= 0:
        return False, "INVALID_AMOUNT"
    return True, "OK"


def block_unverified_wallet(identity, tx):
    if identity == "UNBOUND":
        return False, "UNVERIFIED_IDENTITY"
    return True, "OK"


# =========================================================
# 🧠 FACTORY
# =========================================================
def create_policy_engine(identity_engine, ledger_engine):
    engine = PolicyEngine(identity_engine, ledger_engine)

    engine.add_policy(no_negative_transfer, "NO_NEGATIVE_TRANSFER")
    engine.add_policy(block_unverified_wallet, "IDENTITY_REQUIRED")

    return engine
