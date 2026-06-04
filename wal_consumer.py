import psycopg2
import time
import logging

# ─────────────────────────────────────────────
# DATABASE CONFIG
# ─────────────────────────────────────────────
DB = "dbname=omega_ledger user=postgres password=postgres host=localhost"

# ─────────────────────────────────────────────
# SAFE LOGGING (FIXES YOUR %Y CRASH)
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [WAL] %(levelname)s: %(message)s"
)

def get_latest_sequence(conn):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COALESCE(MAX(global_sequence), 0)
            FROM ledger_wal_stream;
        """)
        return cur.fetchone()[0]

def refresh_projection(conn):
    with conn.cursor() as cur:
        cur.execute("""
            REFRESH MATERIALIZED VIEW CONCURRENTLY ledger_balances_mv;
        """)
    conn.commit()

def main():
    conn = psycopg2.connect(DB)
    conn.autocommit = True

    last_seq = -1

    logging.info("WAL consumer initialized (Stripe-grade baseline mode)")

    while True:
        try:
            seq = get_latest_sequence(conn)

            if seq != last_seq:
                logging.info(f"WAL update detected seq={seq} prev={last_seq}")
                refresh_projection(conn)
                last_seq = seq

            time.sleep(0.5)

        except Exception as e:
            logging.error(f"WAL consumer failure: {str(e)}")
            time.sleep(2)

if __name__ == "__main__":
    main()
