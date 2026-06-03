def fraud_score(tx: dict) -> float:
    score = 0.0

    amount = float(tx.get("amount", 0))

    # High value anomaly
    if amount > 1_000_000:
        score += 0.4

    # Missing recipient risk
    if not tx.get("recipient"):
        score += 0.6

    # Velocity risk
    if tx.get("velocity", 0) > 5:
        score += 0.3

    # Unknown account type risk
    if tx.get("account_type") not in ["TREASURY", "FOUNDER", "SYSTEM"]:
        score += 0.2

    return min(score, 1.0)


def fraud_gate(tx: dict) -> bool:
    return fraud_score(tx) < 0.7
