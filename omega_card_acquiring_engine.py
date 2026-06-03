from omega_spend_gate import spend_treasury
from omega_event_router import route_event
import uuid
import time

def issue_card(treasury_account_id: str):

    card_id = str(uuid.uuid4())

    # 🔥 CREATE REAL EVENT FIRST (NOT DIRECT SPEND)
    event = {
        "event_id": str(uuid.uuid4()),
        "type": "CARD_ISSUED",
        "wallet_id": treasury_account_id,
        "card_id": card_id,
        "timestamp": time.time()
    }

    route_event(event)

    return {
        "card_id": card_id,
        "linked_account": treasury_account_id,
        "status": "ISSUED"
    }


def process_card_purchase(card_id, amount, merchant):
    event = {
        "event_id": str(uuid.uuid4()),
        "type": "SWIPE_AUTH_CAPTURE",
        "card_id": card_id,
        "merchant": merchant,
        "amount": amount
    }

    return route_event(event)
