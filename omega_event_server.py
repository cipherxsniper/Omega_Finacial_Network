from flask import Flask, request
import requests
import os

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

@app.route("/event", methods=["POST"])
def event():
    data = request.json

    event_type = data.get("type")
    path = data.get("path")
    source = data.get("source", "phone2")

    msg = f"""📡 OMEGA EVENT STREAM

TYPE: {event_type}
SOURCE: {source}
PATH: {path}
"""

    send_telegram(msg)

    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5055, debug=False)
