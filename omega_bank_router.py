import sys
from omega_balance_formatter_patch import format_balances

def handle_command(argv, balances_fetcher):
    if len(argv) < 2:
        print("Usage:")
        print("  bank ledger")
        print("  bank balances")
        print("  bank accounts")
        return

    cmd = argv[1].lower()

    # aliases
    if cmd in ["balances", "bal", "b"]:
        balances = balances_fetcher()
        format_balances(balances)
        return

    if cmd == "ledger":
        from omega_ledger_formatter_patch import format_ledger
        rows = balances_fetcher(mode="ledger")
        format_ledger(rows)
        return

    if cmd == "accounts":
        print("🏦 OMEGA ACCOUNTS")
        rows = balances_fetcher(mode="accounts")
        for r in rows:
            print(r)
        return

    print(f"Unknown command: {cmd}")
