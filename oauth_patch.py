def get_credentials():
    import os, sys
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request

    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            return creds
        except Exception:
            creds = None

    if not os.path.exists(CREDS_FILE):
        print("Missing credentials file:", CREDS_FILE)
        sys.exit(1)

    # 🔥 HEADLESS TERMUX SAFE FLOW (NO BROWSER DEPENDENCY)
    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)

    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes=True
    )

    print("\n=== GOOGLE AUTH REQUIRED ===\n")
    print("OPEN THIS LINK MANUALLY ON YOUR PHONE:\n")
    print(auth_url)
    print("\nAfter login:")
    print("1. If Google shows a code → paste it here")
    print("2. If it redirects → copy FULL URL and paste it here")

    raw = input("\nPaste code or URL:\n> ").strip()

    if "code=" in raw:
        from urllib.parse import urlparse, parse_qs
        code = parse_qs(urlparse(raw).query)["code"][0]
    else:
        code = raw

    flow.fetch_token(code=code)
    creds = flow.credentials

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    return creds
