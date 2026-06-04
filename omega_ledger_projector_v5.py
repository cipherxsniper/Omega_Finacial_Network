import psycopg2
from decimal import Decimal
from collections import defaultdict

LEDGER_DB = "dbname=omega_ledger user=postgres"
BANK_DB = "dbname=omega_bank user=postgres"


def safe_account(x):
    if x is None:
        return None
    return str(x)


def fetch_events():
    conn = psycopg2.connect(LEDGER_DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT credit_account, debit_account, amount
        FROM ledger_entries
        WHERE credit_account IS NOT NULL
           OR debit_account IS NOT NULL;
    """)

    rows = cur.fetchall()
    conn.close()
    return rows


def compute_balances(events):
    balances = defaultdict(Decimal)

    for credit, debit, amount in events:
        amount = Decimal(str(amount))

        if credit:
            balances[safe_account(credit)] += amount

        if debit:
            balances[safe_account(debit)] -= amount

    return balances


def project_to_wallets(balances):
    conn = psycopg2.connect(BANK_DB)
    cur = conn.cursor()

    for account_id, balance in balances.items():

        # UUID accounts only update wallets
        if not account_id or len(account_id) != 36:
            continue

        cur.execute("""
            UPDATE wallets
            SET available_balance = %s,
                settled_balance = %s
            WHERE account_id = %s
        """, (float(balance), float(balance), account_id))

    conn.commit()
    conn.close()


def run():
    print("🧠 Omega Ledger v5 Streaming Projector STARTED")

    events = fetch_events()
    balances = compute_balances(events)

    project_to_wallets(balances)

    print("✅ Projection complete")


if __name__ == "__main__":
    run()
