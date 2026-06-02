# =========================================================
# 🔱 POSTGRES → OMEGA EVENT STREAM ADAPTER
# Bridges ALL accounts + ledger into Truth Graph
# =========================================================

from decimal import Decimal

def fetch_all_accounts(conn):
    cur = conn.cursor()
    cur.execute("SELECT id, account_id, currency FROM wallets")
    return [
        {"id": r[0], "account_id": r[1], "currency": r[2]}
        for r in cur.fetchall()
    ]


def fetch_all_ledger(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT id, transaction_id, wallet_id,
               debit_account, credit_account,
               amount, event_type, created_at
        FROM ledger_entries
        ORDER BY created_at ASC
    """)

    events = []

    for r in cur.fetchall():
        events.append({
            "event_id": r[0],
            "transaction_id": r[1],
            "wallet_id": r[2],
            "debit_account": r[3],
            "credit_account": r[4],
            "amount": Decimal(str(r[5])),
            "event_type": r[6],
            "timestamp": str(r[7])
        })

    return events


def build_event_bundle(conn):
    return {
        "wallets": fetch_all_accounts(conn),
        "ledger_events": fetch_all_ledger(conn)
    }
