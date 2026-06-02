import sys

class OutputEngine:
    @staticmethod
    def print_balances(rows):
        print("\n💰 OMEGA BALANCES")
        print("-" * 50)
        for wallet, bal in rows:
            print(f"{wallet:<30} ${bal:,.2f} USD")

    @staticmethod
    def print_ledger(rows):
        print("\n📒 LEDGER (LATEST 50 TX)")
        print("-" * 50)
        for tx in rows:
            print(f"{tx}")

def patch_sys_stdout():
    sys.stdout.reconfigure(line_buffering=True)

patch_sys_stdout()

print("🧱 SINGLE OUTPUT ENGINE ACTIVE")
