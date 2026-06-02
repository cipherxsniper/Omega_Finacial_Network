from omega_money_format import format_money

def print_balances(rows):
    print("💰 OMEGA BALANCES\n")

    for wallet, bal in rows:
        print(f"{wallet} → {format_money(bal)}")

def print_accounts(rows):
    print("🏦 OMEGA ACCOUNTS\n")

    for r in rows:
        print(f"• {r[0]}")
