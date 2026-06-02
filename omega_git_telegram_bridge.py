import os
import time
import subprocess
import requests

REPO = os.path.expanduser("~/Omega-Production")

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def run(cmd):
    return subprocess.run(cmd, shell=True, cwd=REPO, capture_output=True, text=True)

def get_latest_commit():
    result = run("git log -1 --pretty=format:'%h|%s|%ci'")
    if result.stdout:
        parts = result.stdout.split("|")
        return {
            "hash": parts[0],
            "message": parts[1],
            "time": parts[2]
        }
    return None

def send_telegram(msg):
    if not BOT_TOKEN or not CHAT_ID:
        print("[WARN] Telegram not configured")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={
        "chat_id": CHAT_ID,
        "text": msg
    })

def loop():
    last_hash = None

    while True:
        try:
            run("git fetch origin main")

            commit = get_latest_commit()
            if commit and commit["hash"] != last_hash:
                last_hash = commit["hash"]

                msg = (
                    "🧠 OMEGA GIT EVENT\n\n"
                    f"Commit: {commit['hash']}\n"
                    f"Message: {commit['message']}\n"
                    f"Time: {commit['time']}"
                )

                send_telegram(msg)
                print("[EVENT] Sent Telegram update")

        except Exception as e:
            print("[ERROR]", e)

        time.sleep(30)

if __name__ == "__main__":
    loop()
