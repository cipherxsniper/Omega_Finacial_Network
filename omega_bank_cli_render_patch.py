from omega_bank_output_hardener import format_usd, format_balance_row

def render_balances(rows):
    print("\n🏦 OMEGA BANK BALANCES")
    print("-" * 50)

    for wallet_id, balance in rows:
        print(format_balance_row(wallet_id, balance))


def render_ledger(rows):
    print("\n📒 LEDGER (LATEST 50 TX)")
    print("-" * 50)

    for wallet, direction, amount, tx, ts in rows:
        print(f"{tx} | {wallet} | {direction} | {format_usd(amount)}")
