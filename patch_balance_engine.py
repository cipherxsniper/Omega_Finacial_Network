from decimal import Decimal

def compute_balance(cur, wallet_id):
    cur.execute("""
        SELECT direction, amount
        FROM ledger_events
        WHERE wallet_id = ?
    """, (wallet_id,))

    rows = cur.fetchall()

    balance = Decimal("0.00")

    for direction, amount in rows:
        amount = Decimal(str(amount))

        if direction == "CREDIT":
            balance += amount
        else:
            balance -= amount

    return balance
