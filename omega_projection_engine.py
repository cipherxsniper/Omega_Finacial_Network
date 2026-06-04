import psycopg2

BATCH_SIZE = 500


def apply_delta(direction, amount):
    if direction == "CREDIT":
        return amount
    elif direction == "DEBIT":
        return -amount
    return 0


def stream_projector(cursor):
    cursor.execute("""
        SELECT id, wallet_id, direction, amount
        FROM ledger_entries
        WHERE is_finalized = true
        ORDER BY created_at ASC
        LIMIT %s;
    """, (BATCH_SIZE,))

    events = cursor.fetchall()

    for event_id, wallet_id, direction, amount in events:

        delta = apply_delta(direction, float(amount or 0))

        cursor.execute("""
            INSERT INTO wallet_projections (wallet_id, balance, updated_at)
            VALUES (%s, %s, NOW())
            ON CONFLICT (wallet_id)
            DO UPDATE SET
                balance = wallet_projections.balance + EXCLUDED.balance,
                updated_at = NOW();
        """, (wallet_id, delta))

        cursor.execute("""
            UPDATE ledger_entries
            SET is_finalized = is_finalized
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
