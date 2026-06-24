"""
Gmail OAuth Setup — run this ONCE to connect your Gmail account.
Usage:
    python gmail_auth.py
"""
import os
import json
from pathlib import Path

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    os.system("pip install google-auth-oauthlib")
    from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.readonly",
]

ENV_FILE = Path(__file__).parent / ".env"


def update_env(key: str, value: str):
    content = ENV_FILE.read_text() if ENV_FILE.exists() else ""
    lines = content.splitlines()
    found = False
    new_lines = []
    for line in lines:
        if line.startswith(f"{key}="):
            new_lines.append(f"{key}={value}")
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(f"{key}={value}")
    ENV_FILE.write_text("\n".join(new_lines) + "\n")


def main():
    print("\n" + "=" * 60)
    print("  TalentFlow AI — Gmail OAuth Setup")
    print("=" * 60)
    print()

    creds_path = input("Paste the full path to your downloaded JSON file: ").strip().strip('"')

    if not Path(creds_path).exists():
        print(f"\nFile not found: {creds_path}")
        return

    with open(creds_path) as f:
        creds_data = json.load(f)

    client_info = creds_data.get("installed", creds_data.get("web", {}))
    client_id = client_info.get("client_id", "")
    client_secret = client_info.get("client_secret", "")

    print(f"\nClient ID: {client_id[:40]}...")
    print("\nOpening browser — sign in with arnavgadge18@gmail.com and click Allow\n")

    flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    refresh_token = creds.refresh_token
    if not refresh_token:
        print("\nERROR: No refresh token. Revoke access at https://myaccount.google.com/permissions and retry.")
        return

    update_env("GMAIL_CLIENT_ID", client_id)
    update_env("GMAIL_CLIENT_SECRET", client_secret)
    update_env("GMAIL_REFRESH_TOKEN", refresh_token)
    update_env("GMAIL_SENDER_EMAIL", "arnavgadge18@gmail.com")

    print("\n" + "=" * 60)
    print("  Gmail connected!")
    print("=" * 60)
    print("  Sender : arnavgadge18@gmail.com")
    print("  Saved  : .env")
    print("\nRestart the backend and you're live.")


if __name__ == "__main__":
    main()
