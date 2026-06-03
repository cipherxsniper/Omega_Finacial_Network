import os
import requests

ISSUER_API = os.getenv("ISSUER_API", "https://api.stripe.com/v1/issuing/cards")
ISSUER_KEY = os.getenv("ISSUER_SECRET_KEY", "")


def issue_card(cardholder_id, spend_limit=100000):
    payload = {
        "type": "virtual",
        "currency": "usd",
        "cardholder": cardholder_id,
        "spending_controls": {
            "spend_limit": {
                "amount": spend_limit,
                "interval": "all_time"
            }
        }
    }

    headers = {
        "Authorization": f"Bearer {ISSUER_KEY}"
    }

    # REAL ISSUER CALL (NO LOCAL GENERATION)
    r = requests.post(ISSUER_API, json=payload, headers=headers)

    return r.json()
