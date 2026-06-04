import time
from omega_db import connect
from omega_ledger_query import LEDGER_BALANCES_SQL

def fetch_balances(cur):
    cur.execute(LEDGER_BALANCES_SQL)
    return cur.fetchall()

def upsert_projection(cur, account, balance):
    cur.execute("""
        INSERT INTO wallet_projections (account_id, balance, updated_at)
        VALUES (%s, %s, NOW())
        ON CONFLICT (account_id)
        DO UPDATE SET
            balance = EXCLUDED.balance,
            updated_at = NOW();
    """, (account, balance))

def sync_wallets(cur):
    cur.execute("""
        UPDATE wallets w
        SET available_balance = p.balance,
            settled_balance = p.balance
        FROM wallet_projections p
        WHERE w.account_id = p.account_id;
    """)

def run():
    conn = connect("omega_bank")
    conn.autocommit = True
    cur = conn.cursor()

    while True:
        cur.execute("SELECT 1;")

        balances = fetch_balances(cur)

        for account, balance in balances:
            if account is None:
                continue
            upsert_projection(cur, account, float(balance))

        sync_wallets(cur)

        time.sleep(5)

if __name__ == "__main__":
    print("🧠 Omega v5 Projector STARTED")
    run()
