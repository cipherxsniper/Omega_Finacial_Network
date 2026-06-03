import uuid
from datetime import datetime
import psycopg2

DB = "dbname=omega_bank"

def get_conn():
    return psycopg2.connect(DB)

def create_event(event_type, payload):
    """
    STEP 1: ALWAYS CREATE EVENT FIRST (REQUIRED FK ROOT)
    """
    event_id = str(uuid.uuid4())

    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO omega_events (
            event_id,
            event_type,
            payload,
            created_at
        ) VALUES (%s, %s, %s, NOW())
    """, (event_id, event_type, payload))

    conn.commit()
    cur.close()
    conn.close()

    return event_id


def append_ledger(event_id, account_type, account_id, direction, amount, currency="USD"):
    """
    STEP 2: LEDGER WRITES ONLY AFTER EVENT EXISTS
    """
    conn = get_conn()
    cur = conn.cursor()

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
        SELECT
            %s,
            COALESCE(MAX(sequence_number), 0) + 1,
            %s,
            %s,
            %s,
            %s,
            %s,
            NOW()
        FROM ledger_postings
        WHERE event_id = %s
    """, (event_id, account_type, account_id, direction, amount, currency, event_id))

    conn.commit()
    cur.close()
    conn.close()
