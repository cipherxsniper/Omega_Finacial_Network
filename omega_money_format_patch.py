from decimal import Decimal

def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"
