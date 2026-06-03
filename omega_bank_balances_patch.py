from omega_balance_engine_patch import compute_balance, format_usd

def render_balances(cur, wallets):
    print("\n🏦 OMEGA BANK BALANCES")
    print("-" * 40)

    for wallet_id, _ in wallets:
        bal = compute_balance(cur, wallet_id)
        print(f"{wallet_id:<30} {format_usd(bal)}")
