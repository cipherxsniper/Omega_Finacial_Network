import os
import sys

def require_token():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token or len(token) < 20:
        print("❌ INVALID TELEGRAM TOKEN")
        print("SET IT WITH: export TELEGRAM_BOT_TOKEN=...")
        sys.exit(1)

    return token
