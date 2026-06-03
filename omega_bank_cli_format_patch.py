from omega_bank_core_patch import format_usd

# =========================
# 💰 BALANCE DISPLAY
# =========================
def print_balances(rows):
    print("\n💰 OMEGA BANK BALANCES\n")
    print("--------------------------------")

    for wallet_id, balance in rows:
        print(f"{wallet_id:<30} {format_usd(balance)}")


# =========================
# 📒 LEDGER DISPLAY
# =========================
def print_ledger(rows):
    print("\n📒 LEDGER (LATEST TX)\n")

    for row in rows:
        wallet, direction, amount, tx, ts = row
        print(f"{tx} | {wallet} | {direction} | {format_usd(amount)}")
