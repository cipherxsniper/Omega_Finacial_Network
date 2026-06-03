from flask import Flask, request

app = Flask(__name__)

@app.route("/issuer/webhook", methods=["POST"])
def issuer_webhook():
    event = request.json

    # AUTHORIZED / CAPTURED / DECLINED
    print("ISSUER EVENT:", event)

    return {"ok": True}

app.run(port=8080)
