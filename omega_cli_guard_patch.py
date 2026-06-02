import sys

ALLOWED_COMMANDS = {
    "balances",
    "ledger",
    "accounts",
    "send",
    "wallet",
    "scan"
}

def validate_cli():
    if len(sys.argv) < 2:
        return

    cmd = sys.argv[1]

    if cmd not in ALLOWED_COMMANDS:
        raise SystemExit(f"❌ Invalid command: {cmd}")

    # HARD STOP multi-command injection like:
    # bank balances bank ledger
    for arg in sys.argv[2:]:
        if arg in ALLOWED_COMMANDS:
            raise SystemExit("❌ Only ONE bank command allowed per execution")
