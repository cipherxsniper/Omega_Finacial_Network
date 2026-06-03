import uuid
from omega_merchant_processor import create_payment_intent, resolve_merchant
from omega_spend_engine import spend_treasury
from omega_ledger_engine import post_to_ledger

def swipe_card(card, merchant, amount):
    merchant_profile = resolve_merchant(merchant)

    intent = create_payment_intent(card, merchant, amount)

    tx = {
        "event_id": intent["intent_id"],
        "amount": amount,
        "recipient": merchant,
        "velocity": 1,
        "merchant_risk": merchant_profile["risk"]
    }

    # STEP 1 — TREASURY SPEND GATE
    result = spend_treasury(
        event_id=tx["event_id"],
        amount=amount,
        recipient_account=merchant
    )

    if result["status"] != "APPROVED":
        return result

    # STEP 2 — LEDGER POST
    post_to_ledger(tx, direction="DEBIT")

    return {
        "status": "APPROVED",
        "merchant": merchant,
        "amount": amount,
        "intent_id": intent["intent_id"]
    }
