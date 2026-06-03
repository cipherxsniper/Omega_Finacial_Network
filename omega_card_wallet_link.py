TREASURY_ACCOUNT_ID = "THOMAS_LEE_HARVEY_TREASURY_ID"

def link_card_to_treasury(card):
    card["wallet_id"] = TREASURY_ACCOUNT_ID
    return card
