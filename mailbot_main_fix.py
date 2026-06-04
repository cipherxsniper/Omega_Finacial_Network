
import time

# ─────────────────────────────────────────────
# MAIN FLOW FIX (DO NOT ALTER OTHER LOGIC)
# ─────────────────────────────────────────────

def main():
    service = get_service()

    watcher = Watcher(service)
    watcher.start()

    print("MailBot ACTIVE - WATCHING INBOX")

    while True:
        time.sleep(1)


# ─────────────────────────────────────────────
# ENTRY POINT (CRITICAL)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    main()

