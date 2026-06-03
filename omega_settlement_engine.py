import time

PENDING = {}
SETTLED = {}

def authorize(intent):
    PENDING[intent["event_id"]] = intent
    return {"status": "AUTHORIZED", "intent_id": intent["event_id"]}


def capture(intent_id):
    intent = PENDING.get(intent_id)

    if not intent:
        return {"status": "NOT_FOUND"}

    # FINAL SETTLEMENT
    SETTLED[intent_id] = {
        **intent,
        "status": "SETTLED",
        "settled_at": time.time()
    }

    return SETTLED[intent_id]
