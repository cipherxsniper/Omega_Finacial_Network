from omega_ledger_post import post_ledger_event
from omega_spend_gate import spend_treasury
from omega_safety import ensure_uuid, normalize_account_type, normalize_direction

def route_event(event):

    event["event_id"] = ensure_uuid(event.get("event_id"))
    event["aggregate_id"] = ensure_uuid(event.get("aggregate_id"))

    etype = event.get("type")

    if etype == "CARD_ISSUED":
        return {"status": "ROUTED"}

    if etype == "SWIPE_AUTH_CAPTURE":
        return spend_treasury(
            event["event_id"],
            event.get("amount", 0),
            event.get("merchant", "UNKNOWN")
        )

    if etype == "LEDGER_POST":
        return post_ledger_event(event)

    return {"status": "IGNORED"}
