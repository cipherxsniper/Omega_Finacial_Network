from omega_db import get_conn
from omega_safety import ensure_uuid, normalize_account_type, normalize_direction, safe
import json

def post_ledger_event(event):

    conn = get_conn()
    cur = conn.cursor()

    event_id = ensure_uuid(event.get("event_id"))
    aggregate_id = ensure_uuid(event.get("aggregate_id"))

    account_type = normalize_account_type(event.get("account_type"))
    account_id = safe(event.get("account_id"))
    direction = normalize_direction(event.get("direction"))
    amount = float(event.get("amount", 0))
    currency = event.get("currency", "USD")

    cur.execute("""
        INSERT INTO ledger_postings (
            event_id,
            sequence_number,
            account_type,
            account_id,
            direction,
            amount,
            currency,
            created_at
        )
        VALUES (%s, 0, %s, %s, %s, %s, %s, NOW())
    """, (
        event_id,
        account_type,
        account_id,
        direction,
        amount,
        currency
    ))

    conn.commit()
    cur.close()
    conn.close()

    return {"status": "POSTED", "event_id": event_id}
