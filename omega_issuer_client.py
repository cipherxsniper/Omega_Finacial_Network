import requests

STRIPE_API_KEY = "your_key"

def create_card(user_id, limit):
    payload = {
        "currency": "usd",
        "type": "virtual",
        "spending_controls": {
            "allowed_categories": ["all"],
            "spend_limit": limit
        }
    }

    r = requests.post(
        "https://api.stripe.com/v1/issuing/cards",
        auth=(STRIPE_API_KEY, ""),
        data=payload
    )

    return r.json()
