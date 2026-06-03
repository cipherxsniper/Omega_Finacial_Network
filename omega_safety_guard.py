import time

_last_event = {}

def allow(event_id):
    now = time.time()

    if event_id in _last_event:
        if now - _last_event[event_id] < 1:
            return False

    _last_event[event_id] = now
    return True
