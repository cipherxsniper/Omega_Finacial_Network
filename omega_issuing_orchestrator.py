import os
import requests
from uuid import uuid4

STRIPE_SECRET = os.getenv("STRIPE_SECRET_KEY")

class OmegaIssuing:

    def create_virtual_card(self, treasury_account_id: str):
        """
        REAL issuing call via Stripe Issuing (NOT local PAN generation)
        """

        payload = {
            "currency": "usd",
            "type": "virtual",
            "metadata": {
                "treasury_account": treasury_account_id,
                "omega_link": str(uuid4())
            }
        }

        res = requests.post(
            "https://api.stripe.com/v1/issuing/cards",
            auth=(STRIPE_SECRET, ""),
            data=payload
        )

        return res.json()


    def retrieve_card(self, card_id: str):
        res = requests.get(
            f"https://api.stripe.com/v1/issuing/cards/{card_id}",
            auth=(STRIPE_SECRET, "")
        )
        return res.json()
