# omega_projection_validator.py

import psycopg2
from decimal import Decimal
from datetime import datetime

DB = "dbname=omega_bank"

class OmegaProjectionValidator:

    def __init__(self):
        self.conn = psycopg2.connect(DB)
        self.conn.autocommit = True

    def fetch_events(self):
        cur = self.conn.cursor()
        cur.execute("""
            SELECT event_id, event_type, payload, wallet_id, amount, currency
            FROM omega_events
            ORDER BY sequence_number ASC
        """)
        return cur.fetchall()

    def apply_event(self, balances, event):
        event_id, event_type, payload, wallet_id, amount, currency = event

        amount = Decimal(str(amount or 0))

        if wallet_id not in balances:
            balances[wallet_id] = Decimal("0.00")

        # CORE INVARIANT ENGINE
        if event_type in ("TRANSFER", "TRANSFER_INITIATED"):
            balances[wallet_id] += amount

        elif event_type == "GENESIS_ISSUED_V2":
            balances[wallet_id] += Decimal(payload.get("amount", 0))

        elif event_type == "TREASURY_REBALANCE":
            balances[wallet_id] += amount

        elif event_type == "SETTLEMENT_POSTED":
            balances[wallet_id] += amount

        elif event_type == "OMEGA_CAPITAL_FROZEN_V1":
            # freeze does NOT change balance, only state lock
            pass

        return balances

    def validate_invariants(self, balances):
        total = sum(balances.values())

        if total < 0:
            raise Exception("INFLATION DETECTED: NEGATIVE SUPPLY VIOLATION")

        return total

    def rebuild_projection(self):
        events = self.fetch_events()
        balances = {}

        for e in events:
            balances = self.apply_event(balances, e)

        total = self.validate_invariants(balances)

        return balances, total
     def reject_if_inflation(event_batch_total, current_supply):
         if event_batch_total + current_supply > current_supply * 1.0000001:
        raise Exception("OMEGA INFLATION BLOCK: PROJECTION DIVERGENCE DETECTED")
