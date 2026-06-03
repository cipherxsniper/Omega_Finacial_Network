from omega_ledger_post import post_ledger_event

def publish(event):

    if not isinstance(event, dict):
        raise ValueError("EVENT MUST BE DICT")

    if "event_id" not in event:
        import uuid
        event["event_id"] = str(uuid.uuid4())

    if "aggregate_id" not in event or event["aggregate_id"] is None:
        import uuid
        event["aggregate_id"] = str(uuid.uuid4())

    return post_ledger_event(event)
