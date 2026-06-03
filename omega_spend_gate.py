from omega_ledger_post import post_ledger_event
import uuid

def spend_treasury(event_id, amount, recipient_account):

    event = {
        "event_id": event_id,
        "account_type": "TREASURY",
        "account_id": recipient_account,
        "direction": "DEBIT",
        "amount": float(amount),
        "currency": "USD"
    }

    return post_ledger_event(event)
