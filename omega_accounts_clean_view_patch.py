from decimal import Decimal

def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


def print_accounts_clean(cur):
    cur.execute("""
        SELECT id, name
        FROM wallets
        ORDER BY id ASC
    """)

    rows = cur.fetchall()

    print("\n🏦 OMEGA ACCOUNTS")
    print("-" * 50)

    for wallet_id, name in rows:
        print(f"{name:<20} {wallet_id}")

    print("-" * 50)


def print_balances_clean(cur, compute_balance):
    cur.execute("SELECT DISTINCT wallet_id FROM ledger_events")
    wallets = cur.fetchall()

    print("\n💰 OMEGA BANK BALANCES")
    print("-" * 50)

    for (wallet_id,) in wallets:
        bal = compute_balance(cur, wallet_id)
        print(f"{wallet_id:<25} {format_usd(bal)}")
