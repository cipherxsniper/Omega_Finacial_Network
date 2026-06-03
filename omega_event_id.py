import uuid

def new_event_id():
    return str(uuid.uuid4())

def normalize_event(event: dict):
    if "event_id" not in event or not event["event_id"]:
        event["event_id"] = new_event_id()
    return event
