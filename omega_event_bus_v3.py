from omega_ledger_post_v3 import post_ledger_event

def publish(event):

    # HARD GATE
    if not isinstance(event, dict):
        raise ValueError("INVALID_EVENT_TYPE")

    if "event_id" not in event or event["event_id"] is None:
        import uuid
        event["event_id"] = str(uuid.uuid4())

    if "aggregate_id" not in event or event["aggregate_id"] is None:
        import uuid
        event["aggregate_id"] = str(uuid.uuid4())

    return post_ledger_event(event)
