
# ─────────────────────────────
# SAFE ENTRY PATCH (CLEAN)
# ─────────────────────────────

import time

def main():
    service = get_service()
    watcher = Watcher(service)
    watcher.start()

    print("MailBot ACTIVE - WATCHING INBOX")

    while True:
        time.sleep(1)


# MUST ALWAYS BE LAST
if __name__ == "__main__":
    main()

