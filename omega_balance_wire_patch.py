from omega_balance_formatter_patch import format_balances

def wire_bank_balances_output(balances):
    """
    Production-safe wrapper for Omega Bank CLI output layer.
    Ensures formatting is centralized and deterministic.
    """

    # Safety check: prevent None or malformed input crash
    if not balances:
        print("💰 OMEGA BALANCES")
        print("No balances available.")
        return

    # Normalize tuples if needed (defensive layer)
    normalized = []
    for item in balances:
        try:
            wallet_id, balance = item
            normalized.append((wallet_id, balance))
        except Exception:
            continue

    # Delegate to formatter
    format_balances(normalized)

