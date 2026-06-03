def fraud_score(tx):
    score = 0.0

    if tx.get("amount", 0) > 1_000_000:
        score += 0.4

    if not tx.get("recipient"):
        score += 0.6

    return min(score, 1.0)


def fraud_gate(tx):
    return fraud_score(tx) < 0.7
