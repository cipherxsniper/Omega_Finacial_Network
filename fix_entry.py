
import os

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

CREDS_FILE = os.path.expanduser("~/.mailbot_credentials.json")
TOKEN_FILE = os.path.expanduser("~/.mailbot_token.json")

# IMPORTANT: DO NOT RUN OAUTH HERE
# OAuth must ONLY be inside get_credentials()

