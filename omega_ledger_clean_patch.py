from decimal import Decimal

def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


def print_ledger_clean(rows):
    print("\n📒 LEDGER (LATEST 50 TX)")
    print("-" * 50)

    for wallet, direction, amount, tx, ts in rows:
        print(f"{tx} | {wallet} | {direction} | {format_usd(amount)}")
