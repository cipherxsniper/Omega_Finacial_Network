import psycopg2

DB = psycopg2.connect("dbname=omega_bank user=postgres")
cur = DB.cursor()

def rebuild():
    # wipe projection only (NOT ledger)
    cur.execute("DELETE FROM omega_account_balances;")

    # rebuild from REAL event source
    cur.execute("""
        INSERT INTO omega_account_balances (account_id, balance, updated_at)
        SELECT
            w.account_id,
            COALESCE(SUM(
                CASE
                    WHEN e.amount IS NOT NULL THEN e.amount
                    ELSE 0
                END
            ), 0)::NUMERIC(20,2),
            NOW()
        FROM wallets w
        LEFT JOIN omega_events e
            ON e.wallet_id = w.id
        WHERE w.account_id IS NOT NULL
        GROUP BY w.account_id;
    """)

    DB.commit()

if __name__ == "__main__":
    rebuild()
    print("REPLAY COMPLETE: ledger → accounts synced")
