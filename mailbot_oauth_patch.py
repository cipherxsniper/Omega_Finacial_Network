from urllib.parse import urlparse, parse_qs

def patched_oauth_flow(flow, CREDS_FILE, SCOPES):
    # Force modern loopback flow (Google-supported)
    flow.redirect_uri = "http://localhost"

    auth_url, _ = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes=True
    )

    print("\n=== GOOGLE AUTH REQUIRED ===\n")
    print("Open this URL in your phone browser:\n")
    print(auth_url + "\n")

    print("If redirect fails (404), copy FULL URL from browser and paste it here.\n")

    code_or_url = input("> ").strip()

    if "code=" in code_or_url:
        code = parse_qs(urlparse(code_or_url).query)["code"][0]
    else:
        code = code_or_url

    flow.fetch_token(code=code)
    return flow.credentials
