# ── MOVE THIS OUT OF TOP-LEVEL EXECUTION ──

def get_credentials():
    import os
    import sys
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    SCOPES = [
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.send",
    ]

    CREDS_FILE = os.path.expanduser("~/.mailbot_credentials.json")
    TOKEN_FILE = os.path.expanduser("~/.mailbot_token.json")

    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        return creds

    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)

    # TERMUX / HEADLESS SAFE MODE (NO BROWSER DEPENDENCY)
    flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"

    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes=True
    )

    print("\n=== GOOGLE AUTH REQUIRED ===\n")
    print(auth_url)
    print("\nOpen on phone → approve → copy code\n")

    code = input("Paste code:\n> ").strip()

    if not code:
        print("No code provided")
        sys.exit(1)

    flow.fetch_token(code=code)

    creds = flow.credentials

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    return creds
