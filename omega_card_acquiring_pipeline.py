from omega_card_registry_engine import register_card
from omega_card_wallet_link import link_card_to_treasury
from omega_spend_engine import spend_treasury
from omega_ledger_engine import post_to_ledger
import time
import uuid

def issue_card(card):
    # STEP 1 — LINK WALLET
    card = link_card_to_treasury(card)

    # STEP 2 — REGISTER CARD
    card = register_card(card)

    # STEP 3 — LEDGER EVENT
    tx = {
        "event_id": str(uuid.uuid4()),
        "amount": 0,
        "recipient": "CARD_ISSUANCE",
        "timestamp": time.time()
    }

    post_to_ledger(tx, direction="CREDIT")

    return card


def process_card_purchase(card, amount, merchant):
    # STEP 1 — SPEND GATE
    result = spend_treasury(
        event_id=str(uuid.uuid4()),
        amount=amount,
        recipient=merchant
    )

    if result["status"] != "APPROVED":
        return result

    # STEP 2 — LEDGER WRITE
    post_to_ledger(result["tx"], direction="DEBIT")

    return result
