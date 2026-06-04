
from mailbot1 import (
    get_service,
    list_unread,
    get_message,
    parse_headers,
    mark_read,
    intelligent_process_email
)

import time

def run():
    service = get_service()
    seen = set()

    print("MailBot CLEAN RUNTIME ACTIVE")

    while True:
        try:
            msgs = list_unread(service)

            for m in msgs:
                msg_id = m["id"]

                if msg_id in seen:
                    continue

                print("NEW EMAIL:", msg_id)

                full = get_message(service, msg_id)
                if full:
                    full["_headers"] = parse_headers(full)
                    intelligent_process_email(service, full)

                mark_read(service, msg_id)
                seen.add(msg_id)

            time.sleep(8)

        except Exception as e:
            print("ERROR:", e)
            time.sleep(5)


if __name__ == "__main__":
    run()

