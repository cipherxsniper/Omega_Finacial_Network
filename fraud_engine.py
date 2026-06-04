def fraud_score(account_id: str, amount: float, history: dict) -> int:
    """
    Omega Fraud Engine v5.5.1 - Deterministic scoring layer
    Schema-agnostic, null-safe, production hardened
    """

    score = 0

    if amount is None:
        return 100

    amount = float(amount)

    # ─────────────────────────────
    # Risk thresholds
    # ─────────────────────────────
    if amount > 100000:
        score += 50

    # ─────────────────────────────
    # Behavioral velocity signals
    # ─────────────────────────────
    tx_rate = (history or {}).get("tx_per_minute", 0)
    if tx_rate > 20:
        score += 40

    if tx_rate > 50:
        score += 25

    # ─────────────────────────────
    # System sensitivity flags
    # ─────────────────────────────
    if (history or {}).get("is_genesis_related", False):
        score += 30

    # ─────────────────────────────
    # Clamp
    # ─────────────────────────────
    return min(score, 100)


def fraud_gate(score: int) -> bool:
    return score < 80
