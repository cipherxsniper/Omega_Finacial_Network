def print_balances(rows, format_usd):
    print("🏦 OMEGA BANK BALANCES")
    print("-" * 50)

    for wallet_id, balance in rows:
        print(f"{wallet_id:<25} {format_usd(balance)}")
