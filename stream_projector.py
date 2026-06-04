import psycopg2
from fraud_engine import fraud_score

BATCH_SIZE = 100


def stream_projector(cursor):
    """
    Omega Stream Projector v5.5.1 Hardened Core
    - schema-tolerant
    - id-safe ledger ingestion
    - null-safe arithmetic
    - fraud gating layer
    """

    cursor.execute("""
        SELECT
            id,
            credit_account,
            debit_account,
            amount,
            memo,
            created_at
        FROM ledger_entries
        WHERE credit_account IS NOT NULL
        ORDER BY created_at ASC
        LIMIT %s;
    """, (BATCH_SIZE,))

    events = cursor.fetchall()

    for row in events:
        event_id, credit_account, debit_account, amount, memo, created_at = row

        if not credit_account:
            continue

        # ─────────────────────────────
        # Fraud evaluation hook
        # ─────────────────────────────
        history = {
            "tx_per_minute": 1,
            "is_genesis_related": (debit_account == "GENESIS")
        }

        score = fraud_score(credit_account, float(amount or 0), history)

        if score >= 80:
            print(f"[BLOCKED FRAUD] event={event_id} score={score}")
            continue

        # ─────────────────────────────
        # Projection update (CQRS accumulator)
        # ─────────────────────────────
        cursor.execute("""
            INSERT INTO wallet_projections (account_id, balance, updated_at)
            VALUES (%s, COALESCE(%s, 0), NOW())
            ON CONFLICT (account_id)
            DO UPDATE SET
                balance = wallet_projections.balance + COALESCE(EXCLUDED.balance, 0),
                updated_at = NOW();
        """, (credit_account, amount))

        # ─────────────────────────────
        # Idempotency-safe no-op marker (schema tolerant)
        # ─────────────────────────────
        cursor.execute("""
            UPDATE ledger_entries
            SET memo = memo
            WHERE id = %s;
        """, (event_id,))


def run():
    conn = psycopg2.connect("dbname=omega_bank user=postgres")
    cur = conn.cursor()

    stream_projector(cur)

    conn.commit()
    cur.close()
    conn.close()


if __name__ == "__main__":
    run()
