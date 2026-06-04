def get_credentials():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        return creds

    if not os.path.exists(CREDS_FILE):
        print("Missing credentials file:", CREDS_FILE)
        sys.exit(1)

    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)

    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes=True
    )

    print("\n=== GOOGLE AUTH REQUIRED ===")
    print("Open this URL on ANY device:\n")
    print(auth_url + "\n")

    code = input("Paste authorization code here:\n> ").strip()

    if not code:
        print("No auth code provided")
        sys.exit(1)

    flow.fetch_token(code=code)

    creds = flow.credentials

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    return creds
