import subprocess
from decimal import Decimal
from omega_shell import main as shell_main

def run_psql_bank():
    subprocess.run(["python3", "omega_psql_bridge.py"], check=False)

def run_ledger():
    subprocess.run(["python3", "inspect_ledger.py"], check=False)

def run_accounts():
    subprocess.run(["python3", "omega_account_state_sync_v1.py"], check=False)

def run_network():
    subprocess.run(["python3", "omega_bank_shell.py"], check=False)

def full_network_snapshot():
    subprocess.run(["python3", "bank_unified.py"], check=False)

def main():
    print("════════════════════════════════════════")
    print("🏦 OMEGA BANK NETWORK ORCHESTRATOR")
    print("════════════════════════════════════════")

    run_psql_bank()
    run_ledger()
    run_accounts()
    full_network_snapshot()

    print("════════════════════════════════════════")
    print("✅ BANK NETWORK COMPLETE SNAPSHOT GENERATED")
    print("════════════════════════════════════════")

if __name__ == "__main__":
    main()
