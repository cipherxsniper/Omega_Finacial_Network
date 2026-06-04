import psycopg2
import time
import uuid
from decimal import Decimal

BANK_DB = "dbname=omega_bank user=postgres"
LEDGER_DB = "dbname=omega_ledger user=postgres"

def fetch_ledger_balances():
    conn = psycopg2.connect(LEDGER_DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT account,
               SUM(CASE WHEN credit_account = account THEN amount ELSE 0 END)
             - SUM(CASE WHEN debit_account = account THEN amount ELSE 0 END)
        FROM (
            SELECT credit_account AS account, debit_account, credit_account, amount
            FROM ledger_entries
        ) t
        GROUP BY account;
    """)

    rows = cur.fetchall()
    conn.close()

    return {r[0]: Decimal(str(r[1])) for r in rows}


def fetch_wallet_balances():
    conn = psycopg2.connect(BANK_DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT a.id, w.available_balance
        FROM wallets w
        JOIN accounts a ON a.id = w.account_id;
    """)

    rows = cur.fetchall()
    conn.close()

    return {str(r[0]): Decimal(str(r[1])) for r in rows}


def submit_correction(account_id, drift):
    """
    NEVER touches wallets directly.
    Uses transaction router pattern.
    """

    direction = "CREDIT" if drift > 0 else "DEBIT"

    conn = psycopg2.connect(BANK_DB)
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO ledger_entries (
            id,
            transaction_id,
            wallet_id,
            debit_account,
            credit_account,
            amount,
            memo,
            event_type,
            hash,
            created_at,
            direction
        )
        VALUES (
            gen_random_uuid(),
            gen_random_uuid(),
            (SELECT id FROM wallets WHERE account_id = %s LIMIT 1),
            %s,
            %s,
            %s,
            'AUTO_RECONCILIATION',
            'RECONCILE',
            md5(random()::text),
            NOW(),
            %s
        )
    """, (
        account_id,
        "SYSTEM",
        account_id,
        abs(float(drift)),
        direction
    ))

    conn.commit()
    conn.close()


def reconcile():
    print("🧠 Omega Reconciler v3 STARTED")

    ledger = fetch_ledger_balances()
    wallets = fetch_wallet_balances()

    all_accounts = set(list(ledger.keys()) + list(wallets.keys()))

    for acc in all_accounts:
        lbal = ledger.get(acc, Decimal("0"))
        wbal = wallets.get(acc, Decimal("0"))

        drift = lbal - wbal

        if abs(drift) > Decimal("0.01"):
            print(f"⚠️ Drift detected {acc}: {drift}")
            submit_correction(acc, drift)

        else:
            print(f"✅ OK {acc}")


if __name__ == "__main__":
    while True:
        reconcile()
        time.sleep(10)
