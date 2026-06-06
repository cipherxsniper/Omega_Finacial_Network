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

def subscribe(event_type, handler):
    # Lightweight in-process subscription registry
    if not hasattr(subscribe, '_handlers'):
        subscribe._handlers = {}
    subscribe._handlers.setdefault(event_type, []).append(handler)

def dispatch(event):
    publish(event)
    handlers = getattr(subscribe, '_handlers', {})
    for handler in handlers.get(event.get('event_type', ''), []):
        handler(event)
