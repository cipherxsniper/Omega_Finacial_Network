def get_credentials():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        return creds

    # -----------------------------
    # TERMUX SAFE MANUAL FLOW
    # -----------------------------
    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)

    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes="true"
    )

    console.print("\n[bold cyan]GOOGLE AUTH REQUIRED[/bold cyan]")
    console.print("[yellow]Open this URL on your phone/browser:[/yellow]\n")
    console.print(auth_url + "\n")

    code = Prompt.ask("[cyan]Paste authorization code here[/cyan]")

    flow.fetch_token(code=code)

    creds = flow.credentials

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    return creds
