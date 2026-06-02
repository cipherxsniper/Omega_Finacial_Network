from omega_balance_engine_patch import format_usd

def render_ledger(rows):
    print("\n📒 LEDGER (LATEST TX)")
    print("-" * 40)

    for row in rows:
        wallet, direction, amount, tx, ts = row
        amount = format_usd(amount)

        print(f"{tx} | {wallet} | {direction} | {amount}")
