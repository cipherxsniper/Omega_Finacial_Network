#!/usr/bin/env python3
import sys
import traceback
from datetime import datetime

def safe_print_error(e: Exception):
    print("\n🧨 OMEGA BANK CRITICAL ERROR")
    print("-" * 40)
    print(f"TIME: {datetime.utcnow().isoformat()}Z")
    print(f"ERROR: {str(e)}")
    print("\nTRACE:")
    traceback.print_exc()
    print("-" * 40 + "\n")

def validate_args(min_args: int):
    if len(sys.argv) < min_args:
        print("\n🏦 OMEGA BANK CLI")
        print("────────────────────────────")
        print("Usage:")
        print("  bank balances")
        print("  bank ledger")
        print("  bank send <from> <to> <amount>")
        print("  bank accounts\n")
        sys.exit(1)

def run_safely():
    validate_args(2)

    cmd = sys.argv[1]

    # Import AFTER validation (prevents broken imports killing CLI startup)
    from bank import (
        cmd_balances,
        cmd_ledger,
        cmd_send
    )

    if cmd == "balances":
        cmd_balances()

    elif cmd == "ledger":
        cmd_ledger()

    elif cmd == "send":
        if len(sys.argv) != 5:
            print("Usage: bank send <from> <to> <amount>")
            sys.exit(1)

        cmd_send(sys.argv[2], sys.argv[3], sys.argv[4])

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)

if __name__ == "__main__":
    try:
        run_safely()
    except Exception as e:
        safe_print_error(e)
        sys.exit(1)

def log_event(event):
    with open("bank_runtime.log", "a") as f:
        f.write(f"{datetime.utcnow().isoformat()} | {event}\n")
