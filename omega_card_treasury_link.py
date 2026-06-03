from omega_runtime_router import balance

def link_card_to_treasury(card_id, treasury_id):
    return {
        "card_id": card_id,
        "treasury": treasury_id,
        "status": "LINKED"
    }
