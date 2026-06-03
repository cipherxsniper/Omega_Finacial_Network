from omega_db import get_conn
from omega_runtime_safety_v3 import safe

def post_ledger_event(event):

    conn = get_conn()
    cur = conn.cursor()

    try:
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
            event["event_id"],
            event["account_type"],
            safe(event.get("account_id")),
            event["direction"],
            float(event.get("amount", 0)),
            event.get("currency", "USD")
        ))

        conn.commit()

        return {"status": "POSTED", "event_id": event["event_id"]}

    except Exception as e:
        conn.rollback()
        return {"status": "FAILED", "error": str(e)}

    finally:
        cur.close()
        conn.close()
