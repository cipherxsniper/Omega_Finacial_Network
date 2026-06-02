def print_balances(rows, format_usd):
    print("\n🏦 OMEGA BANK BALANCES")
    print("-" * 50)

    for wallet_id, balance in rows:
        print(f"{wallet_id:<36} {format_usd(balance)}")
