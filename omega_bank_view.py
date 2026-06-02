from omega_global_truth_scanner_v3 import run_scan

def format_money(x):
    try:
        return str(x)
    except:
        return "0"

def check_bank():
    snap = run_scan()

    accounts = snap.get("wallet_map", {})
    usd_total = snap.get("usd_total", "0")
    account_count = snap.get("accounts", len(accounts))

    # normalize view
    bank_view = {
        "accounts_total": account_count,
        "usd_total_system": format_money(usd_total),
        "accounts": accounts
    }

    return bank_view


if __name__ == "__main__":
    result = check_bank()

    print("🔱 OMEGA BANK GLOBAL VIEW")
    print(result)
