from omega_balance_formatter_patch import format_balances
from omega_ledger_formatter_patch import format_ledger

# Example usage hooks (wired into your CLI handlers)

def show_balances(balances):
    format_balances(balances)

def show_ledger(rows):
    format_ledger(rows)
