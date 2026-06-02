from decimal import Decimal

def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


def format_balance_row(wallet_id, balance):
    return f"{wallet_id:<25} {format_usd(balance)}"


def format_raw_tuple_safe(row):
    """
    Converts ANY raw DB tuple into clean output if possible.
    Prevents accidental leakage of Decimal/raw prints.
    """
    if isinstance(row, tuple) and len(row) == 2:
        return format_balance_row(row[0], row[1])
    return str(row)
