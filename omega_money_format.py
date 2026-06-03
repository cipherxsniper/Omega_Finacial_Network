from decimal import Decimal

def format_money(value):
    if value is None:
        value = Decimal("0")

    value = Decimal(value)

    # format with commas + 2 decimals
    formatted = f"${value:,.2f} USD"
    return formatted
