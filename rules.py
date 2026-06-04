"""
Rule registry for the Omega Fraud Engine.

Each rule is a pure callable: (TransactionContext) -> RuleResult.
Rules are registered via @RuleRegistry.register() and executed
in priority order by the engine.

Adding a new rule:
  1. Define a function matching RuleFn signature.
  2. Decorate with @RuleRegistry.register(name=..., max_points=..., priority=...).
  3. Done — no engine changes required.
"""
from __future__ import annotations

import logging
from typing import Callable, List, NamedTuple

from .models import RuleResult, ScoringRule, TransactionContext

logger = logging.getLogger(__name__)

# Type alias for a rule callable
RuleFn = Callable[[TransactionContext], RuleResult]


class _RegisteredRule(NamedTuple):
    metadata: ScoringRule
    fn: RuleFn
    priority: int   # lower = runs first


class RuleRegistry:
    """
    Registry of all active scoring rules.
    Thread-safe for read access (rules are registered at import time).
    """

    _rules: list[_RegisteredRule] = []

    @classmethod
    def register(
        cls,
        *,
        name: str,
        description: str,
        max_points: int,
        priority: int = 100,
        is_terminal: bool = False,
    ) -> Callable[[RuleFn], RuleFn]:
        """Class-level decorator to register a scoring rule."""

        def decorator(fn: RuleFn) -> RuleFn:
            metadata = ScoringRule(
                name=name,
                description=description,
                max_points=max_points,
                is_terminal=is_terminal,
            )
            cls._rules.append(_RegisteredRule(metadata, fn, priority))
            cls._rules.sort(key=lambda r: r.priority)
            logger.debug("Registered rule '%s' (priority=%d)", name, priority)
            return fn

        return decorator

    @classmethod
    def all_rules(cls) -> list[_RegisteredRule]:
        return list(cls._rules)

    @classmethod
    def rule_names(cls) -> list[str]:
        return [r.metadata.name for r in cls._rules]


# ─────────────────────────────────────────────────────────────
# Rule definitions
# (priority values control execution order; lower runs first)
# ─────────────────────────────────────────────────────────────

@RuleRegistry.register(
    name="null_amount_guard",
    description="Treats a missing/zero amount as maximum-risk terminal signal.",
    max_points=100,
    priority=1,
    is_terminal=True,
)
def _null_amount_guard(ctx: TransactionContext) -> RuleResult:
    # amount=0.0 after coercion from None is caught upstream; this catches
    # explicit zero-amount transactions that slip through.
    if ctx.amount == 0.0:
        return RuleResult(
            rule_name="null_amount_guard",
            points_added=100,
            triggered=True,
            reason="Zero-amount transaction is treated as invalid.",
        )
    return RuleResult(rule_name="null_amount_guard", points_added=0, triggered=False)


@RuleRegistry.register(
    name="high_value_threshold",
    description="Flags transactions exceeding the high-value threshold ($100,000).",
    max_points=50,
    priority=10,
)
def _high_value_threshold(ctx: TransactionContext) -> RuleResult:
    THRESHOLD = 100_000.0
    if ctx.amount > THRESHOLD:
        return RuleResult(
            rule_name="high_value_threshold",
            points_added=50,
            triggered=True,
            reason=f"Amount {ctx.amount:,.2f} exceeds threshold {THRESHOLD:,.2f}.",
        )
    return RuleResult(rule_name="high_value_threshold", points_added=0, triggered=False)


@RuleRegistry.register(
    name="velocity_moderate",
    description="Flags accounts transacting more than 20 times per minute.",
    max_points=40,
    priority=20,
)
def _velocity_moderate(ctx: TransactionContext) -> RuleResult:
    LIMIT = 20.0
    if ctx.history.tx_per_minute > LIMIT:
        return RuleResult(
            rule_name="velocity_moderate",
            points_added=40,
            triggered=True,
            reason=f"tx_per_minute={ctx.history.tx_per_minute} exceeds limit {LIMIT}.",
        )
    return RuleResult(rule_name="velocity_moderate", points_added=0, triggered=False)


@RuleRegistry.register(
    name="genesis_account_flag",
    description="Adds risk weight for transactions involving genesis-related accounts.",
    max_points=30,
    priority=30,
)
def _genesis_account_flag(ctx: TransactionContext) -> RuleResult:
    if ctx.history.is_genesis_related:
        return RuleResult(
            rule_name="genesis_account_flag",
            points_added=30,
            triggered=True,
            reason="Account is flagged as genesis-related.",
        )
    return RuleResult(rule_name="genesis_account_flag", points_added=0, triggered=False)


@RuleRegistry.register(
    name="velocity_extreme",
    description="Additional amplification for extreme velocity (>50 tx/min).",
    max_points=25,
    priority=40,
)
def _velocity_extreme(ctx: TransactionContext) -> RuleResult:
    LIMIT = 50.0
    if ctx.history.tx_per_minute > LIMIT:
        return RuleResult(
            rule_name="velocity_extreme",
            points_added=25,
            triggered=True,
            reason=f"tx_per_minute={ctx.history.tx_per_minute} exceeds extreme limit {LIMIT}.",
        )
    return RuleResult(rule_name="velocity_extreme", points_added=0, triggered=False)


@RuleRegistry.register(
    name="failed_auth_spike",
    description="Penalises accounts with repeated authentication failures (>=5).",
    max_points=20,
    priority=50,
)
def _failed_auth_spike(ctx: TransactionContext) -> RuleResult:
    LIMIT = 5
    if ctx.history.failed_auth_count >= LIMIT:
        return RuleResult(
            rule_name="failed_auth_spike",
            points_added=20,
            triggered=True,
            reason=f"failed_auth_count={ctx.history.failed_auth_count} >= {LIMIT}.",
        )
    return RuleResult(rule_name="failed_auth_spike", points_added=0, triggered=False)


@RuleRegistry.register(
    name="country_mismatch",
    description="Adds risk weight when the transaction originates from an unexpected country.",
    max_points=15,
    priority=60,
)
def _country_mismatch(ctx: TransactionContext) -> RuleResult:
    if ctx.history.country_mismatch:
        return RuleResult(
            rule_name="country_mismatch",
            points_added=15,
            triggered=True,
            reason="Transaction country does not match account's registered country.",
        )
    return RuleResult(rule_name="country_mismatch", points_added=0, triggered=False)


@RuleRegistry.register(
    name="new_account_high_value",
    description="Extra risk for accounts <30 days old transacting >$10,000.",
    max_points=20,
    priority=70,
)
def _new_account_high_value(ctx: TransactionContext) -> RuleResult:
    AGE_LIMIT = 30
    AMOUNT_LIMIT = 10_000.0
    if ctx.history.account_age_days < AGE_LIMIT and ctx.amount > AMOUNT_LIMIT:
        return RuleResult(
            rule_name="new_account_high_value",
            points_added=20,
            triggered=True,
            reason=(
                f"Account age {ctx.history.account_age_days}d < {AGE_LIMIT}d "
                f"and amount {ctx.amount:,.2f} > {AMOUNT_LIMIT:,.2f}."
            ),
        )
    return RuleResult(rule_name="new_account_high_value", points_added=0, triggered=False)
