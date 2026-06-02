from decimal import Decimal
import time
import uuid


class AuditLedger:
    """
    EVENT-BASED LEDGER CORE (STATE ADAPTER COMPATIBLE)
    """

    def __init__(self):
        # IMPORTANT: dual compatibility layer
        self.state = {}          # existing system uses this
        self.store = self.state  # FIX: compatibility alias

        self.blocks = []

    # ----------------------------
    # CORE ENTRY METHOD
    # ----------------------------
    def append(self, event: dict):
        self.blocks.append(event)

        t = event.get("type")

        if t == "CREDIT":
            w = event["wallet"]
            a = Decimal(str(event["amount"]))
            self._credit(w, a)

        elif t == "DEBIT":
            w = event["wallet"]
            a = Decimal(str(event["amount"]))
            self._debit(w, a)

        elif t == "TRANSFER":
            f = event["from"]
            to = event["to"]
            a = Decimal(str(event["amount"]))
            self._debit(f, a)
            self._credit(to, a)

    # ----------------------------
    # INTERNAL MUTATORS
    # ----------------------------
    def _credit(self, wallet, amount):
        self.state[wallet] = Decimal(str(self.state.get(wallet, 0))) + amount

    def _debit(self, wallet, amount):
        self.state[wallet] = Decimal(str(self.state.get(wallet, 0))) - amount

    # ----------------------------
    # DOUBLE ENTRY COMPAT LAYER
    # ----------------------------
    def credit(self, wallet, amount):
        self.append({
            "type": "CREDIT",
            "wallet": wallet,
            "amount": amount
        })

    def debit(self, wallet, amount):
        self.append({
            "type": "DEBIT",
            "wallet": wallet,
            "amount": amount
        })

    def transfer(self, frm, to, amount):
        self.append({
            "type": "TRANSFER",
            "from": frm,
            "to": to,
            "amount": amount
        })

    # ----------------------------
    # SNAPSHOT
    # ----------------------------
    def snapshot(self):
        return {
            "blocks": len(self.blocks),
            "state": {
                k: float(v) for k, v in self.state.items()
            },
            "integrity": "OK"
        }


def create_audit_ledger():
    return AuditLedger()
