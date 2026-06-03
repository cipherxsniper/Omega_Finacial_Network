from omega_event_router import route_event

# 🔱 BALANCE (LIVE LEDGER QUERY LATER HOOK)
def get_balance(account="TREASURY"):
    return {"balance": "LIVE_LEDGER_VIEW"}

# 🔱 REAL TRANSFER (NOW ROUTED THROUGH EVENT SYSTEM)
def transfer_funds(sender, recipient, amount):

    return route_event({
        "type": "SPEND",
        "event_id": None,
        "amount": amount,
        "merchant": recipient,
        "sender": sender
    })
