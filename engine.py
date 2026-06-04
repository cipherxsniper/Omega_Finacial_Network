"""
Omega Fraud Engine – core orchestrator.

FraudEngine is stateless and thread-safe; a single instance can be shared
across an entire process. Rule execution, scoring, clamping, and gate
decisions are all performed here.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from .exceptions import ConfigurationError, InvalidTransactionError, RuleExecutionError
from .models import (
    AccountHistory,
    FraudGateDecision,
    FraudScore,
    GateDecision,
    RiskTier,
    RuleResult,
    ScoringRule,
    TransactionContext,
)
from .rules import RuleRegistry

logger = logging.getLogger(__name__)


class FraudEngine:
    """
    Deterministic, rule-based fraud scoring and gate engine.

    Usage::

        engine = FraudEngine()
        ctx = TransactionContext(
            account_id="acct_001",
            amount=150_000.0,
            history=AccountHistory(tx_per_minute=5),
        )
        decision = engine.evaluate(ctx)
        if not decision.is_allowed:
            raise PaymentBlocked(decision.score.summary())

    Configuration
    -------------
    block_threshold : int
        Score at or above this value results in BLOCK. Default 80.
    review_threshold : int
        Score at or above this value (but below block_threshold) results in
        REVIEW instead of ALLOW. Default 60.
    score_ceiling : int
        Maximum possible score (clamped). Default 100.
    """

    def __init__(
        self,
        *,
        block_threshold: int = 80,
        review_threshold: int = 60,
        score_ceiling: int = 100,
    ) -> None:
        if not (0 < review_threshold < block_threshold <= score_ceiling):
            raise ConfigurationError(
                "Thresholds must satisfy: 0 < review_threshold "
                f"< block_threshold <= score_ceiling. "
                f"Got review={review_threshold}, block={block_threshold}, "
                f"ceiling={score_ceiling}."
            )
        self.block_threshold = block_threshold
        self.review_threshold = review_threshold
        self.score_ceiling = score_ceiling
        logger.info(
            "FraudEngine initialised — block=%d review=%d ceiling=%d "
            "rules=%d",
            block_threshold,
            review_threshold,
            score_ceiling,
            len(RuleRegistry.all_rules()),
        )

    # ──────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────

    def evaluate(self, ctx: TransactionContext) -> FraudGateDecision:
        """
        Run all rules against *ctx* and return a gate decision.

        This method never raises; rule errors are logged and skipped so that
        a single bad rule cannot take down the payment flow.
        """
        score = self._score(ctx)
        decision = self._gate(score)
        logger.info(
            "evaluate request_id=%s account=%s score=%d decision=%s",
            ctx.request_id,
            ctx.account_id,
            score.clamped_score,
            decision.decision,
        )
        return decision

    def score_only(self, ctx: TransactionContext) -> FraudScore:
        """Return a FraudScore without making a gate decision (useful for analytics)."""
        return self._score(ctx)

    # ──────────────────────────────────────────────────────────
    # Factory helpers — build context from raw primitives
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def build_context(
        account_id: str,
        amount: Optional[float],
        history: Optional[dict],
    ) -> TransactionContext:
        """
        Construct a TransactionContext from the legacy raw-dict interface.

        Raises InvalidTransactionError on invalid inputs so callers get a
        descriptive error rather than a bare AttributeError/TypeError.
        """
        if not account_id or not str(account_id).strip():
            raise InvalidTransactionError("account_id", "must be a non-empty string")

        # Treat None amount as zero; upstream null-guard rule will max-score it.
        coerced_amount: float
        if amount is None:
            coerced_amount = 0.0
        else:
            try:
                coerced_amount = float(amount)
            except (TypeError, ValueError) as exc:
                raise InvalidTransactionError(
                    "amount", f"cannot be converted to float: {exc}"
                ) from exc

        if coerced_amount < 0:
            raise InvalidTransactionError("amount", "must be >= 0")

        raw = history or {}
        try:
            acct_history = AccountHistory(
                tx_per_minute=float(raw.get("tx_per_minute", 0)),
                is_genesis_related=bool(raw.get("is_genesis_related", False)),
                failed_auth_count=int(raw.get("failed_auth_count", 0)),
                avg_tx_amount=float(raw.get("avg_tx_amount", 0.0)),
                account_age_days=int(raw.get("account_age_days", 0)),
                country_mismatch=bool(raw.get("country_mismatch", False)),
            )
        except (TypeError, ValueError) as exc:
            raise InvalidTransactionError("history", str(exc)) from exc

        return TransactionContext(
            account_id=str(account_id),
            amount=coerced_amount,
            history=acct_history,
        )

    # ──────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────

    def _score(self, ctx: TransactionContext) -> FraudScore:
        raw_score = 0
        rule_results: list[RuleResult] = []

        for registered in RuleRegistry.all_rules():
            rule_meta = registered.metadata
            try:
                result = registered.fn(ctx)
            except Exception as exc:  # noqa: BLE001
                logger.error(
                    "Rule '%s' raised an unexpected error for account '%s': %r",
                    rule_meta.name,
                    ctx.account_id,
                    exc,
                )
                # Degrade gracefully: log, skip, continue
                result = RuleResult(
                    rule_name=rule_meta.name,
                    points_added=0,
                    triggered=False,
                    reason=f"Rule execution error: {exc!r}",
                )

            rule_results.append(result)
            raw_score += result.points_added

            if result.triggered and rule_meta.is_terminal:
                logger.debug(
                    "Terminal rule '%s' triggered — short-circuiting for account '%s'.",
                    rule_meta.name,
                    ctx.account_id,
                )
                break

        clamped = min(raw_score, self.score_ceiling)
        return FraudScore(
            request_id=ctx.request_id,
            account_id=ctx.account_id,
            raw_score=raw_score,
            clamped_score=clamped,
            risk_tier=RiskTier.from_score(clamped),
            rule_results=tuple(rule_results),
            evaluated_at=datetime.utcnow(),
        )

    def _gate(self, score: FraudScore) -> FraudGateDecision:
        if score.clamped_score >= self.block_threshold:
            decision = GateDecision.BLOCK
        elif score.clamped_score >= self.review_threshold:
            decision = GateDecision.REVIEW
        else:
            decision = GateDecision.ALLOW

        return FraudGateDecision(score=score, decision=decision)
