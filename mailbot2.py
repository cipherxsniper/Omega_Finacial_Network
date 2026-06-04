import os
import time
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.readonly",
]

CREDS_FILE = os.environ.get(
    "GOOGLE_CREDS_FILE",
    os.path.expanduser("~/.mailbot_credentials.json")
)

TOKEN_FILE = os.path.expanduser("~/.mailbot_token.json")


# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────

def get_service():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
            creds = flow.run_local_server(port=0, open_browser=False)

        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


# ─────────────────────────────────────────────
# GMAIL HELPERS
# ─────────────────────────────────────────────

def list_unread(service):
    res = service.users().messages().list(
        userId="me",
        labelIds=["INBOX", "UNREAD"],
        maxResults=20
    ).execute()

    return res.get("messages", [])


def get_message(service, msg_id):
    return service.users().messages().get(
        userId="me",
        id=msg_id,
        format="metadata"
    ).execute()


def mark_read(service, msg_id):
    service.users().messages().modify(
        userId="me",
        id=msg_id,
        body={"removeLabelIds": ["UNREAD"]}
    ).execute()


def trash(service, msg_id):
    service.users().messages().trash(
        userId="me",
        id=msg_id
    ).execute()


# ─────────────────────────────────────────────
# CLASSIFIER
# ─────────────────────────────────────────────

def classify(headers, snippet):
    text = (
        headers.get("From", "").lower() + " " +
        headers.get("Subject", "").lower() + " " +
        snippet.lower()
    )

    if any(x in text for x in ["unsubscribe", "newsletter", "promo"]):
        return "TRASH"

    if any(x in text for x in ["invoice", "receipt", "payment", "bank", "stripe"]):
        return "FINANCE"

    return "INBOX"


def parse_headers(msg):
    headers = {}
    for h in msg.get("payload", {}).get("headers", []):
        headers[h["name"]] = h["value"]
    return headers


# ─────────────────────────────────────────────
# 🧨 BULK DELETE ENGINE (HUMAN GATE)
# ─────────────────────────────────────────────

def delete_all_emails(service):
    confirm = input("TYPE 'DELETE ALL CONFIRM' TO WIPE INBOX: ")

    if confirm != "DELETE ALL CONFIRM":
        print("ABORTED - NO ACTION TAKEN")
        return

    print("DELETING ALL EMAILS...")

    msgs = service.users().messages().list(
        userId="me",
        labelIds=["INBOX"]
    ).execute().get("messages", [])

    for m in msgs:
        try:
            trash(service, m["id"])
            print("TRASHED:", m["id"])
        except Exception as e:
            print("ERROR:", e)

    print("DONE - ALL EMAILS MOVED TO TRASH")


# ─────────────────────────────────────────────
# MAIN LOOP
# ─────────────────────────────────────────────

def main():
    service = get_service()

    print("MailBot v2 ACTIVE — watching inbox...")
    print("Type 'delete' + ENTER anytime to trigger bulk delete mode.")

    seen = set()

    while True:
        try:
            # manual trigger check
            if os.path.exists("DELETE_TRIGGER"):
                os.remove("DELETE_TRIGGER")
                delete_all_emails(service)

            msgs = list_unread(service)

            for m in msgs:
                msg_id = m["id"]

                if msg_id in seen:
                    continue

                msg = get_message(service, msg_id)
                headers = parse_headers(msg)
                snippet = msg.get("snippet", "")

                label = classify(headers, snippet)

                print(f"NEW EMAIL: {msg_id} | {label}")

                if label == "TRASH":
                    trash(service, msg_id)

                mark_read(service, msg_id)
                seen.add(msg_id)

            time.sleep(8)

        except Exception as e:
            print("ERROR:", e)
            time.sleep(5)


# ─────────────────────────────────────────────
# ENTRYPOINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    main()
