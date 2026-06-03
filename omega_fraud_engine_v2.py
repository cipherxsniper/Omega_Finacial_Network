def fraud_score(tx):
    score = 0.0

    # Amount risk
    if tx["amount"] > 1_000_000:
        score += 0.3

    # Merchant risk
    score += tx.get("merchant_risk", 0)

    # Velocity risk
    if tx.get("velocity", 0) > 3:
        score += 0.4

    return min(score, 1.0)


def fraud_gate(tx):
    return fraud_score(tx) < 0.65
