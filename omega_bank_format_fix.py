from decimal import Decimal

def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


def print_balances(rows):
    print("\n🏦 OMEGA BANK BALANCES")
    print("-" * 50)

    for wallet_id, balance in rows:
        print(f"{wallet_id:<25} {format_usd(balance)}")


def print_ledger(rows):
    print("\n📒 LEDGER (LATEST 50 TX)")
    print("-" * 50)

    for row in rows:
        # flexible unpack (safe for sqlite rows)
        wallet = row[0]
        direction = row[1]
        amount = format_usd(row[2])
        tx = row[3] if len(row) > 3 else "N/A"

        print(f"{tx} | {wallet} | {direction} | {amount}")
