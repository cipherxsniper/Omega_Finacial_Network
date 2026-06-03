import uuid

def generate_card():
    return {
        "card_id": str(uuid.uuid4()),
        "pan": None,   # issuer only
        "cvv": None,   # issuer only
        "exp": "06/29",
        "status": "ISSUED"
    }
