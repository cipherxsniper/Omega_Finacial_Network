import sys

def route():
    if len(sys.argv) < 2:
        print("Usage: bank <balances|ledger|send|accounts>")
        return

    cmd = sys.argv[1].strip().lower()

    if cmd == "balances":
        return "balances"
    if cmd == "ledger":
        return "ledger"
    if cmd == "accounts":
        return "accounts"
    if cmd == "send":
        return "send"

    raise SystemExit(f"Unknown command: {cmd}")
