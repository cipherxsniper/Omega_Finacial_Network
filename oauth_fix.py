from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
import os

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

CREDS_FILE = os.path.expanduser("~/.mailbot_credentials.json")
TOKEN_FILE = os.path.expanduser("~/.mailbot_token.json")


def get_credentials():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        return creds

    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)

    # 🔥 CRITICAL FIX: stable loopback (NOT random port)
    creds = flow.run_local_server(
        host="127.0.0.1",
        port=8080,
        open_browser=True
    )

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    return creds


if __name__ == "__main__":
    c = get_credentials()
    print("AUTH SUCCESS:", bool(c))
