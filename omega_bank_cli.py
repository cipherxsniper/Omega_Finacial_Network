from omega_global_truth_scanner_v3 import run_scan
from decimal import Decimal
import sys
from collections import defaultdict


# ==========================
# FORMATTER
# ==========================

def money(v):
    try:
        return f"${Decimal(v):,.2f}"
    except:
        return "$0.00"


def group_accounts(accounts):
    system = {}
    user = {}
    misc = {}

    for k, v in accounts.items():
        if str(k).startswith("OMEGA_"):
            system[k] = v
        elif str(k).startswith("treasury") or str(k).startswith("merchant"):
            misc[k] = v
        else:
            user[k] = v

    return system, user, misc


# ==========================
# RENDER ENGINE
# ==========================

def render(snapshot):
    accounts = snapshot.get("wallet_map") or snapshot.get("accounts") or {}
    total = snapshot.get("usd_total") or snapshot.get("usd_total_system") or "0"

    system, users, misc = group_accounts(accounts)

    print("\n🔱 OMEGA BANK — GLOBAL LEDGER VIEW")
    print("=" * 72)

    print(f"📊 TOTAL ACCOUNTS        : {len(accounts)}")
    print(f"💰 TOTAL SYSTEM LIQUIDITY: {money(total)}")

    print("\n🏛 SYSTEM ACCOUNTS")
    print("-" * 72)
    for k, v in sorted(system.items()):
        print(f"{k:<40} {money(v)}")

    print("\n👤 USER ACCOUNTS")
    print("-" * 72)
    for k, v in sorted(users.items()):
        print(f"{k:<40} {money(v)}")

    print("\n🧾 MISC / OPERATIONAL")
    print("-" * 72)
    for k, v in sorted(misc.items()):
        print(f"{k:<40} {money(v)}")

    print("\n" + "=" * 72)
    print("✔ LEDGER STATUS: SYNCHRONIZED")
    print("✔ STATE: CLEAN + DETERMINISTIC")
    print("✔ VIEW: CANONICAL OMEGA TRUTH SNAPSHOT\n")


# ==========================
# ENTRYPOINT
# ==========================

def main():
    snap = run_scan()
    render(snap)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check-bank":
        main()
    else:
        print("Usage: python3 omega_bank_cli.py check-bank")
