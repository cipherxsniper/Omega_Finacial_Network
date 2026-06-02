"""
╔══════════════════════════════════════════════════════════════════════╗
║   OMEGA GENESIS v2 — DISTRIBUTED BANKING OPERATING SYSTEM           ║
║   Layers: Mempool → Liquidity → Overdraft → Credit Insurance →       ║
║           Multi-Node Consensus → Genesis Settlement →                ║
║           FX Netting → Settlement Compression → Ledger Commit        ║
╚══════════════════════════════════════════════════════════════════════╝
"""

# ── stdlib only, zero external deps ──────────────────────────────────
import hashlib
import logging
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("OmegaGenesis")


# ═══════════════════════════════════════════════════════════════════════
# SECTION 0 — CONSTANTS & ENUMS
# ═══════════════════════════════════════════════════════════════════════

GENESIS_ACCOUNT        = "OMEGA_SYSTEM_TREASURY"
FRAUD_THRESHOLD        = 0.85
DRIFT_EPSILON          = 0.0001

PRIORITY_GENESIS       = 0
PRIORITY_NORMAL        = 1
PRIORITY_BATCH         = 2
PRIORITY_BACKGROUND    = 3


class TxStatus(str, Enum):
    QUEUED      = "QUEUED"
    PROCESSING  = "PROCESSING"
    SETTLED     = "SETTLED"
    REJECTED    = "REJECTED"
    FRAUD       = "FRAUD"
    COMPRESSED  = "COMPRESSED"   # netted away by compression engine
    FX_PENDING  = "FX_PENDING"   # awaiting FX conversion


class AnomalyType(str, Enum):
    GHOST_LEDGER_ACCOUNT   = "GHOST_LEDGER_ACCOUNT"
    BANK_ONLY_ACCOUNT      = "BANK_ONLY_ACCOUNT"
    LEDGER_ONLY_ACCOUNT    = "LEDGER_ONLY_ACCOUNT"
    FILE_SYSTEM_ORPHAN     = "FILE_SYSTEM_ORPHAN"
    DOUBLE_ENTRY_IMBALANCE = "DOUBLE_ENTRY_IMBALANCE"
    GENESIS_MISMATCH       = "GENESIS_MISMATCH"


class NodeRole(str, Enum):
    BANK_NODE    = "BANK_NODE"
    LEDGER_NODE  = "LEDGER_NODE"
    TREASURY_NODE = "TREASURY_NODE"
    RISK_NODE    = "RISK_NODE"


# ═══════════════════════════════════════════════════════════════════════
# SECTION 1 — TRANSACTION MODEL
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class MempoolTransaction:
    id: str
    from_account: str
    to_account: str
    amount: float                                # always in `currency`
    currency: str        = "USD"
    amount_usd: float    = 0.0                   # filled by FX layer
    priority: int        = PRIORITY_NORMAL
    timestamp: str       = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: TxStatus     = TxStatus.QUEUED
    fraud_score: float   = 0.0
    reason: str          = "TRANSFER"
    source: str          = "INTERNAL"            # INTERNAL | EXTERNAL | FX_NET
    netting_group: str   = ""                    # set by compression engine

    def hash(self) -> str:
        raw = f"{self.id}:{self.from_account}:{self.to_account}:{self.amount}:{self.currency}:{self.timestamp}"
        return hashlib.sha256(raw.encode()).hexdigest()


# ═══════════════════════════════════════════════════════════════════════
# SECTION 2 — FX ENGINE (CROSS-BORDER RATES + CONVERSION)
# ═══════════════════════════════════════════════════════════════════════

# Spot rates to USD — in production replace with live feed
_DEFAULT_RATES: dict[str, float] = {
    "USD": 1.0000,
    "EUR": 1.0850,
    "GBP": 1.2710,
    "JPY": 0.0067,
    "CHF": 1.1050,
    "CAD": 0.7350,
    "AUD": 0.6520,
    "SGD": 0.7480,
    "HKD": 0.1280,
    "MXN": 0.0580,
}


class FXEngine:
    """
    Real-time FX conversion and cross-currency netting.
    All internal settlement positions are normalised to USD.
    """

    def __init__(self, rates: Optional[dict[str, float]] = None):
        self.rates: dict[str, float] = rates or dict(_DEFAULT_RATES)
        self.conversion_log: list[dict] = []

    def rate(self, currency: str) -> float:
        r = self.rates.get(currency.upper())
        if r is None:
            raise ValueError(f"[FX] Unknown currency: {currency}")
        return r

    def to_usd(self, amount: float, currency: str) -> float:
        return round(amount * self.rate(currency), 6)

    def from_usd(self, amount_usd: float, currency: str) -> float:
        return round(amount_usd / self.rate(currency), 6)

    def update_rate(self, currency: str, new_rate: float):
        old = self.rates.get(currency, None)
        self.rates[currency.upper()] = new_rate
        log.info(f"[FX] Rate updated {currency}: {old} → {new_rate}")

    def convert_tx(self, tx: MempoolTransaction) -> MempoolTransaction:
        """Stamp amount_usd on the transaction (non-destructive)."""
        tx.amount_usd = self.to_usd(tx.amount, tx.currency)
        if tx.currency != "USD":
            self.conversion_log.append({
                "tx_id":       tx.id,
                "currency":    tx.currency,
                "amount":      tx.amount,
                "amount_usd":  tx.amount_usd,
                "rate":        self.rate(tx.currency),
                "ts":          datetime.now(timezone.utc).isoformat(),
            })
            log.debug(f"[FX] {tx.amount:.2f} {tx.currency} = ${tx.amount_usd:.2f} USD  (tx {tx.id[:8]}…)")
        else:
            tx.amount_usd = tx.amount
        return tx


# ═══════════════════════════════════════════════════════════════════════
# SECTION 3 — SETTLEMENT COMPRESSION ENGINE (NETTING)
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class NetPosition:
    account: str
    net_usd: float        # positive = receive, negative = send
    gross_sends: float
    gross_receives: float
    tx_count: int


class SettlementCompressionEngine:
    """
    Multilateral netting: collapses N bilateral flows into the minimum
    number of settlement instructions required to achieve the same
    net positions — identical to how CHIPS/CLS operates intraday.

    Example:
        A→B $100, B→C $100, C→A $100   →   zero net settlement (3 txns → 0)
        A→B $100, A→C $50              →   A sends $150, B receives $100, C $50
    """

    def __init__(self, fx: FXEngine):
        self.fx = fx
        self.compression_runs: list[dict] = []

    # ── build net position map ────────────────────────────────────────

    def compute_net_positions(
        self, txns: list[MempoolTransaction]
    ) -> dict[str, NetPosition]:
        pos: dict[str, NetPosition] = {}

        def _get(acct: str) -> NetPosition:
            if acct not in pos:
                pos[acct] = NetPosition(acct, 0.0, 0.0, 0.0, 0)
            return pos[acct]

        for tx in txns:
            amount_usd = tx.amount_usd if tx.amount_usd else self.fx.to_usd(tx.amount, tx.currency)
            s = _get(tx.from_account)
            r = _get(tx.to_account)
            s.net_usd       -= amount_usd
            s.gross_sends   += amount_usd
            s.tx_count      += 1
            r.net_usd       += amount_usd
            r.gross_receives += amount_usd
            r.tx_count      += 1

        return pos

    # ── produce compressed settlement instructions ────────────────────

    def compress(
        self, txns: list[MempoolTransaction]
    ) -> tuple[list[MempoolTransaction], list[MempoolTransaction]]:
        """
        Returns (compressed_settlements, cancelled_originals).
        compressed_settlements: minimal set of net settlement txns.
        cancelled_originals:    original txns that are now superseded.
        """
        if not txns:
            return [], []

        positions = self.compute_net_positions(txns)

        # Split into senders (net_usd < 0) and receivers (net_usd > 0)
        senders   = sorted(
            [(acct, p) for acct, p in positions.items() if p.net_usd < -DRIFT_EPSILON],
            key=lambda x: x[1].net_usd,
        )
        receivers = sorted(
            [(acct, p) for acct, p in positions.items() if p.net_usd > DRIFT_EPSILON],
            key=lambda x: -x[1].net_usd,
        )

        send_q    = [[acct, abs(p.net_usd)] for acct, p in senders]
        recv_q    = [[acct, p.net_usd]      for acct, p in receivers]

        compressed: list[MempoolTransaction] = []
        si = ri = 0

        while si < len(send_q) and ri < len(recv_q):
            sender,   send_amt  = send_q[si]
            receiver, recv_amt  = recv_q[ri]

            settle_amt = min(send_amt, recv_amt)

            if settle_amt < DRIFT_EPSILON:
                if send_amt <= DRIFT_EPSILON:
                    si += 1
                if recv_amt <= DRIFT_EPSILON:
                    ri += 1
                continue

            net_tx = MempoolTransaction(
                id           = str(uuid.uuid4()),
                from_account = sender,
                to_account   = receiver,
                amount       = settle_amt,
                amount_usd   = settle_amt,
                currency     = "USD",
                priority     = PRIORITY_BATCH,
                reason       = "NET_SETTLEMENT",
                source       = "FX_NET",
                status       = TxStatus.QUEUED,
            )
            compressed.append(net_tx)

            send_q[si][1] -= settle_amt
            recv_q[ri][1] -= settle_amt

            if send_q[si][1] < DRIFT_EPSILON:
                si += 1
            if recv_q[ri][1] < DRIFT_EPSILON:
                ri += 1

        # Mark originals as compressed
        for tx in txns:
            tx.status = TxStatus.COMPRESSED

        gross_count = len(txns)
        net_count   = len(compressed)
        ratio       = (1 - net_count / gross_count) * 100 if gross_count else 0

        self.compression_runs.append({
            "ts":              datetime.now(timezone.utc).isoformat(),
            "gross_txns":      gross_count,
            "net_txns":        net_count,
            "compression_pct": round(ratio, 1),
        })

        log.info(
            f"[COMPRESS] {gross_count} txns → {net_count} net settlements "
            f"({ratio:.1f}% compression)"
        )

        return compressed, txns


# ═══════════════════════════════════════════════════════════════════════
# SECTION 4 — LIQUIDITY ENGINE
# ═══════════════════════════════════════════════════════════════════════

class LiquidityEngine:
    """
    Tracks real-time spendable vs reserved vs credit-pool liquidity.
    Updated live after every settlement.
    """

    def __init__(self, initial_spendable: float = 0.0):
        self.spendable          = initial_spendable
        self.reserved           = 0.0
        self.credit_limit_pool  = 0.0
        self._history: list[dict] = []

    def available(self) -> float:
        return self.spendable - self.reserved

    def reserve(self, amount: float, label: str = ""):
        self.reserved += amount
        log.debug(f"[LIQUIDITY] Reserved ${amount:.2f}  label={label!r}")

    def release_reserve(self, amount: float):
        self.reserved = max(0.0, self.reserved - amount)

    def apply_settlement(self, amount: float):
        """Called after a settlement completes — reduces spendable."""
        self.spendable -= amount
        self._snapshot()

    def apply_receipt(self, amount: float):
        self.spendable += amount
        self._snapshot()

    def can_fund(self, amount: float) -> bool:
        return self.available() >= amount

    def _snapshot(self):
        self._history.append({
            "ts":        datetime.now(timezone.utc).isoformat(),
            "spendable": self.spendable,
            "reserved":  self.reserved,
            "available": self.available(),
        })

    def report(self) -> dict:
        return {
            "spendable":        round(self.spendable, 2),
            "reserved":         round(self.reserved, 2),
            "available":        round(self.available(), 2),
            "credit_pool":      round(self.credit_limit_pool, 2),
        }


# ═══════════════════════════════════════════════════════════════════════
# SECTION 5 — OVERDRAFT ENGINE
# ═══════════════════════════════════════════════════════════════════════

class OverdraftEngine:
    """
    Controlled negative-balance authority backed by Genesis reserve.
    Limit map: account → max overdraft in USD.
    """

    DEFAULT_LIMIT = 0.0

    def __init__(self, limit_map: Optional[dict[str, float]] = None):
        self.limit_map:    dict[str, float] = limit_map or {}
        self.exposure_map: dict[str, float] = defaultdict(float)
        self.overdraft_log: list[dict] = []

    def limit(self, account: str) -> float:
        return self.limit_map.get(account, self.DEFAULT_LIMIT)

    def can_overdraw(self, account: str, amount: float, balance: float) -> bool:
        shortfall = amount - balance
        if shortfall <= 0:
            return True   # no overdraft needed
        headroom = self.limit(account) - self.exposure_map[account]
        return shortfall <= headroom

    def record_overdraft(self, account: str, shortfall: float):
        self.exposure_map[account] += shortfall
        self.overdraft_log.append({
            "account":   account,
            "shortfall": shortfall,
            "ts":        datetime.now(timezone.utc).isoformat(),
        })
        log.warning(f"[OVERDRAFT] {account}  shortfall=${shortfall:.2f}  "
                    f"total_exposure=${self.exposure_map[account]:.2f}")

    def repay(self, account: str, amount: float):
        self.exposure_map[account] = max(0.0, self.exposure_map[account] - amount)


# ═══════════════════════════════════════════════════════════════════════
# SECTION 6 — CREDIT INSURANCE LAYER
# ═══════════════════════════════════════════════════════════════════════

class CreditInsuranceLayer:
    """
    Insurance-backed settlement safety buffer.
    Premium = 1% of insured amount; claims drawn from risk pool.
    """

    def __init__(self, coverage_limit: float = 5_000_000.0):
        self.coverage_limit   = coverage_limit
        self.active_exposure  = 0.0
        self.risk_pool        = 0.0
        self.claims: list[dict] = []

    def can_cover(self, amount: float) -> bool:
        return (self.active_exposure + amount) <= self.coverage_limit

    def insure(self, account: str, amount: float) -> float:
        premium = round(amount * 0.01, 6)
        self.risk_pool       += premium
        self.active_exposure += amount
        return premium

    def cover_loss(self, account: str, amount: float) -> bool:
        if self.risk_pool >= amount:
            self.risk_pool       -= amount
            self.active_exposure -= amount
            self.claims.append({
                "account": account,
                "amount":  amount,
                "ts":      datetime.now(timezone.utc).isoformat(),
            })
            log.warning(f"[INSURANCE] Claim paid ${amount:.2f} for {account}  "
                        f"pool_remaining=${self.risk_pool:.2f}")
            return True
        log.error(f"[INSURANCE] ⚠ Pool exhausted — cannot cover ${amount:.2f} for {account}")
        return False

    def report(self) -> dict:
        return {
            "coverage_limit":  self.coverage_limit,
            "active_exposure": round(self.active_exposure, 2),
            "risk_pool":       round(self.risk_pool, 2),
            "claims_paid":     len(self.claims),
        }


# ═══════════════════════════════════════════════════════════════════════
# SECTION 7 — MULTI-NODE BANKING SYSTEM
# ═══════════════════════════════════════════════════════════════════════

class BankingNode:
    """
    Represents an independent participant in the settlement network.
    Each node validates and signs-off on transactions.
    """

    def __init__(self, node_id: str, role: NodeRole):
        self.node_id      = node_id
        self.role         = role
        self.balance_store: dict[str, float] = {}
        self.approval_log: list[str] = []

    def approve(self, tx: MempoolTransaction) -> bool:
        """
        Role-specific approval logic.
        RISK_NODE:    blocks high fraud scores
        LEDGER_NODE:  blocks zero/negative amounts
        Others:       always approve
        """
        if self.role == NodeRole.RISK_NODE:
            ok = tx.fraud_score <= FRAUD_THRESHOLD
        elif self.role == NodeRole.LEDGER_NODE:
            ok = tx.amount_usd > 0
        else:
            ok = True

        if ok:
            self.approval_log.append(tx.id)
        return ok

    def apply_transaction(self, tx: MempoolTransaction):
        amt = tx.amount_usd or tx.amount
        self.balance_store[tx.to_account] = (
            self.balance_store.get(tx.to_account, 0.0) + amt
        )
        self.balance_store[tx.from_account] = (
            self.balance_store.get(tx.from_account, 0.0) - amt
        )


class ConsensusEngine:
    """
    Majority-node approval gate.
    Requires strict majority (floor(N/2) + 1).
    Genesis override bypasses consensus entirely.
    """

    def __init__(self, nodes: list[BankingNode]):
        self.nodes     = nodes
        self.decisions: list[dict] = []

    def reach_consensus(self, tx: MempoolTransaction) -> tuple[bool, int]:
        # Genesis is sovereign — never blocked
        if tx.from_account == GENESIS_ACCOUNT or tx.to_account == GENESIS_ACCOUNT:
            return True, len(self.nodes)

        approvals = sum(1 for node in self.nodes if node.approve(tx))
        required  = len(self.nodes) // 2 + 1
        passed    = approvals >= required

        self.decisions.append({
            "tx_id":     tx.id,
            "approvals": approvals,
            "required":  required,
            "passed":    passed,
        })

        if not passed:
            log.warning(f"[CONSENSUS] BLOCKED {tx.id[:8]}…  {approvals}/{required} approvals")

        return passed, approvals

    def broadcast(self, tx: MempoolTransaction):
        """After consensus, apply to all nodes."""
        for node in self.nodes:
            node.apply_transaction(tx)


# ═══════════════════════════════════════════════════════════════════════
# SECTION 8 — EXTERNAL PAYMENT GATEWAY
# ═══════════════════════════════════════════════════════════════════════

class ExternalGateway:
    """
    Ingestion adapter for external payment sources.
    Normalises arbitrary payloads into MempoolTransactions.
    """

    SUPPORTED_SOURCES = {"STRIPE", "ACH", "WIRE", "SWIFT", "CRYPTO", "API"}

    def __init__(self, fx: FXEngine):
        self.fx             = fx
        self.ingestion_log: list[dict] = []

    def ingest(self, source: str, payload: dict) -> MempoolTransaction:
        if source.upper() not in self.SUPPORTED_SOURCES:
            log.warning(f"[GATEWAY] Unknown source '{source}' — treating as API")

        currency = payload.get("currency", "USD").upper()
        amount   = float(payload["amount"])

        tx = MempoolTransaction(
            id           = payload.get("id", str(uuid.uuid4())),
            from_account = payload["from"],
            to_account   = payload["to"],
            amount       = amount,
            currency     = currency,
            fraud_score  = float(payload.get("fraud_score", 0.0)),
            reason       = payload.get("reason", "EXTERNAL_PAYMENT"),
            source       = source.upper(),
            priority     = PRIORITY_NORMAL,
        )
        tx = self.fx.convert_tx(tx)

        self.ingestion_log.append({
            "source":     source,
            "tx_id":      tx.id,
            "amount":     amount,
            "currency":   currency,
            "amount_usd": tx.amount_usd,
            "ts":         datetime.now(timezone.utc).isoformat(),
        })

        log.info(f"[GATEWAY] Ingested from {source}  {tx.amount:.2f} {currency} "
                 f"= ${tx.amount_usd:.2f} USD")
        return tx


# ═══════════════════════════════════════════════════════════════════════
# SECTION 9 — MEMPOOL
# ═══════════════════════════════════════════════════════════════════════

class GenesisMempool:
    def __init__(self):
        self.pending_transactions: list[MempoolTransaction] = []
        self.processing:  set[str] = set()
        self.settled:     set[str] = set()
        self.rejected:    list[MempoolTransaction] = []

    def depth(self) -> int:
        return len(self.pending_transactions)

    def stats(self) -> dict:
        return {
            "pending":    len(self.pending_transactions),
            "processing": len(self.processing),
            "settled":    len(self.settled),
            "rejected":   len(self.rejected),
        }


def ingest_transaction(mempool: GenesisMempool, tx: MempoolTransaction) -> bool:
    if tx.id in mempool.processing or tx.id in mempool.settled:
        return False
    if tx.from_account == GENESIS_ACCOUNT or tx.to_account == GENESIS_ACCOUNT:
        tx.priority = PRIORITY_GENESIS
    mempool.pending_transactions.append(tx)
    log.info(f"[INGEST] {tx.id[:8]}… | {tx.from_account} → {tx.to_account} "
             f"| {tx.amount:.2f} {tx.currency} (${tx.amount_usd:.2f} USD)")
    return True


def validate(tx: MempoolTransaction) -> tuple[bool, str]:
    if tx.amount <= 0:
        return False, "INVALID_AMOUNT"
    if tx.amount_usd <= 0:
        return False, "INVALID_USD_AMOUNT"
    if tx.fraud_score > FRAUD_THRESHOLD:
        return False, f"FRAUD_SCORE_EXCEEDED ({tx.fraud_score:.2f})"
    if not tx.from_account or not tx.to_account:
        return False, "MISSING_ACCOUNT"
    if tx.from_account == tx.to_account and tx.from_account != GENESIS_ACCOUNT:
        return False, "SELF_TRANSFER"
    return True, "OK"


def sort_mempool(mempool: GenesisMempool):
    mempool.pending_transactions.sort(key=lambda tx: (tx.priority, tx.timestamp))


# ═══════════════════════════════════════════════════════════════════════
# SECTION 10 — GLOBAL TRANSACTION ROUTER
# ═══════════════════════════════════════════════════════════════════════

ROUTING_PIPELINE = [
    "FX_CONVERT",
    "FRAUD_VALIDATE",
    "LIQUIDITY_CHECK",
    "OVERDRAFT_CHECK",
    "INSURANCE_BACKSTOP",
    "NODE_CONSENSUS",
    "SETTLEMENT",
    "LEDGER_COMMIT",
]


class GlobalRouter:
    """
    Executes the ordered settlement pipeline for every transaction.
    Each stage can PASS, WARN, or BLOCK.
    """

    def route(self, tx: MempoolTransaction) -> list[str]:
        return list(ROUTING_PIPELINE)

    def describe(self) -> str:
        return " → ".join(ROUTING_PIPELINE)


# ═══════════════════════════════════════════════════════════════════════
# SECTION 11 — GENESIS SETTLEMENT ENGINE (v2)
# ═══════════════════════════════════════════════════════════════════════

class GenesisSettlementEngine:
    """
    Full-stack settlement engine.
    Integrates: FX, Compression, Liquidity, Overdraft,
                Credit Insurance, Multi-Node Consensus, Ledger.
    """

    def __init__(
        self,
        initial_balances:  Optional[dict[str, float]] = None,
        overdraft_limits:  Optional[dict[str, float]] = None,
        fx_rates:          Optional[dict[str, float]] = None,
        insurance_limit:   float = 5_000_000.0,
    ):
        # ── core balance store ────────────────────────────────────────
        self.balances: dict[str, float] = initial_balances or {}
        self.balances.setdefault(GENESIS_ACCOUNT, 10_000_000.0)

        # ── sub-systems ───────────────────────────────────────────────
        self.fx          = FXEngine(fx_rates)
        self.compression = SettlementCompressionEngine(self.fx)
        self.liquidity   = LiquidityEngine(
            initial_spendable=sum(v for v in self.balances.values())
        )
        self.overdraft   = OverdraftEngine(overdraft_limits or {})
        self.insurance   = CreditInsuranceLayer(insurance_limit)
        self.router      = GlobalRouter()

        # ── consensus nodes ───────────────────────────────────────────
        self.nodes = [
            BankingNode("NODE-BANK",     NodeRole.BANK_NODE),
            BankingNode("NODE-LEDGER",   NodeRole.LEDGER_NODE),
            BankingNode("NODE-TREASURY", NodeRole.TREASURY_NODE),
            BankingNode("NODE-RISK",     NodeRole.RISK_NODE),
        ]
        self.consensus = ConsensusEngine(self.nodes)

        # ── gateway ───────────────────────────────────────────────────
        self.gateway = ExternalGateway(self.fx)

        # ── state ─────────────────────────────────────────────────────
        self.mempool     = GenesisMempool()
        self.ledger_log: list[dict]  = []
        self.snapshots:  list[dict]  = []
        self.anomalies:  list[dict]  = []

    # ── balance helpers ───────────────────────────────────────────────

    def get_balance(self, account: str) -> float:
        return self.balances.get(account, 0.0)

    def _debit(self, account: str, amount: float):
        self.balances[account] = self.get_balance(account) - amount
        self.liquidity.apply_settlement(amount)

    def _credit(self, account: str, amount: float):
        self.balances[account] = self.get_balance(account) + amount
        self.liquidity.apply_receipt(amount)

    # ── full pipeline settlement ──────────────────────────────────────

    def execute_settlement(self, tx: MempoolTransaction) -> tuple[bool, str]:
        """
        Runs tx through full routing pipeline.
        Returns (success, stage_stopped_at).
        """
        pipeline = self.router.route(tx)

        for stage in pipeline:

            # ── FX_CONVERT ────────────────────────────────────────────
            if stage == "FX_CONVERT":
                tx = self.fx.convert_tx(tx)

            # ── FRAUD_VALIDATE ────────────────────────────────────────
            elif stage == "FRAUD_VALIDATE":
                valid, reason = validate(tx)
                if not valid:
                    return False, f"FRAUD_VALIDATE:{reason}"

            # ── LIQUIDITY_CHECK ───────────────────────────────────────
            elif stage == "LIQUIDITY_CHECK":
                balance = self.get_balance(tx.from_account)
                if tx.from_account == GENESIS_ACCOUNT:
                    pass   # genesis never liquidity-blocked
                elif balance < tx.amount_usd:
                    # fall through to overdraft stage
                    pass

            # ── OVERDRAFT_CHECK ───────────────────────────────────────
            elif stage == "OVERDRAFT_CHECK":
                if tx.from_account == GENESIS_ACCOUNT:
                    continue
                balance   = self.get_balance(tx.from_account)
                shortfall = tx.amount_usd - balance
                if shortfall > 0:
                    if self.overdraft.can_overdraw(tx.from_account, tx.amount_usd, balance):
                        self.overdraft.record_overdraft(tx.from_account, shortfall)
                        # Genesis temporarily funds the shortfall
                        self._credit(tx.from_account, shortfall)
                        self._debit(GENESIS_ACCOUNT, shortfall)
                        self._log_entry(
                            GENESIS_ACCOUNT, tx.from_account,
                            shortfall, "GENESIS_OVERDRAFT_FUNDING"
                        )
                    else:
                        # Overdraft limit exceeded → try insurance
                        pass   # handled in next stage

            # ── INSURANCE_BACKSTOP ────────────────────────────────────
            elif stage == "INSURANCE_BACKSTOP":
                if tx.from_account == GENESIS_ACCOUNT:
                    continue
                balance   = self.get_balance(tx.from_account)
                shortfall = tx.amount_usd - balance
                if shortfall > 0:
                    if self.insurance.can_cover(shortfall):
                        premium = self.insurance.insure(tx.from_account, shortfall)
                        covered = self.insurance.cover_loss(tx.from_account, shortfall)
                        if covered:
                            self._credit(tx.from_account, shortfall)
                            self._debit(GENESIS_ACCOUNT, shortfall)
                            self._log_entry(
                                GENESIS_ACCOUNT, tx.from_account,
                                shortfall, "INSURANCE_CLAIM_SETTLEMENT"
                            )
                        else:
                            return False, "INSURANCE_BACKSTOP:POOL_EXHAUSTED"
                    else:
                        return False, "INSURANCE_BACKSTOP:COVERAGE_EXCEEDED"

            # ── NODE_CONSENSUS ────────────────────────────────────────
            elif stage == "NODE_CONSENSUS":
                passed, approvals = self.consensus.reach_consensus(tx)
                if not passed:
                    return False, f"NODE_CONSENSUS:BLOCKED ({approvals}/{len(self.nodes)})"

            # ── SETTLEMENT ────────────────────────────────────────────
            elif stage == "SETTLEMENT":
                self._debit(tx.from_account, tx.amount_usd)
                self._credit(tx.to_account, tx.amount_usd)
                self.consensus.broadcast(tx)

            # ── LEDGER_COMMIT ─────────────────────────────────────────
            elif stage == "LEDGER_COMMIT":
                self._log_entry(
                    tx.from_account, tx.to_account,
                    tx.amount_usd, tx.reason, tx.hash()
                )
                log.info(
                    f"[SETTLE ✓] {tx.id[:8]}… | {tx.from_account} → {tx.to_account} "
                    f"| ${tx.amount_usd:.2f} USD"
                )

        return True, "SETTLED"

    # ── double-entry ledger writer ────────────────────────────────────

    def _log_entry(self, debit_acct, credit_acct, amount, event_type, tx_hash=""):
        self.ledger_log.append({
            "debit_account":  debit_acct,
            "credit_account": credit_acct,
            "amount":         round(amount, 6),
            "event_type":     event_type,
            "hash":           tx_hash,
            "created_at":     datetime.now(timezone.utc).isoformat(),
        })

    # ── snapshot ──────────────────────────────────────────────────────

    def snapshot_state(self):
        snap = {
            "timestamp":       datetime.now(timezone.utc).isoformat(),
            "balances":        dict(self.balances),
            "mempool":         self.mempool.stats(),
            "genesis_balance": self.get_balance(GENESIS_ACCOUNT),
            "liquidity":       self.liquidity.report(),
            "insurance":       self.insurance.report(),
            "ledger_entries":  len(self.ledger_log),
            "compression_runs": len(self.compression.compression_runs),
        }
        self.snapshots.append(snap)
        log.info(
            f"[SNAPSHOT] Genesis=${snap['genesis_balance']:,.2f}  "
            f"Liquidity={snap['liquidity']}  "
            f"Insurance pool=${snap['insurance']['risk_pool']:,.2f}"
        )
        return snap

    # ── state loaders ─────────────────────────────────────────────────

    def load_bank_state(self) -> dict:
        return dict(self.balances)

    def load_ledger_state(self) -> dict:
        net: dict[str, float] = {}
        for e in self.ledger_log:
            net[e["debit_account"]]  = net.get(e["debit_account"],  0) - e["amount"]
            net[e["credit_account"]] = net.get(e["credit_account"], 0) + e["amount"]
        return net

    # ── anomaly classifier ────────────────────────────────────────────

    def classify_anomalies(self) -> list[dict]:
        bank   = self.load_bank_state()
        ledger = self.load_ledger_state()
        all_accounts = set(bank) | set(ledger)
        anomalies = []

        for acc in all_accounts:
            b = bank.get(acc)
            l = ledger.get(acc)
            if b is not None and l is None:
                anomalies.append({"account": acc, "type": AnomalyType.BANK_ONLY_ACCOUNT})
            elif l is not None and b is None:
                anomalies.append({"account": acc, "type": AnomalyType.LEDGER_ONLY_ACCOUNT})
            elif b is not None and l is not None:
                drift = abs(b - l)
                if drift > DRIFT_EPSILON:
                    atype = (AnomalyType.GENESIS_MISMATCH
                             if acc == GENESIS_ACCOUNT
                             else AnomalyType.DOUBLE_ENTRY_IMBALANCE)
                    anomalies.append({"account": acc, "type": atype, "drift": round(drift, 4)})

        self.anomalies = anomalies
        return anomalies


# ═══════════════════════════════════════════════════════════════════════
# SECTION 12 — MEMPOOL CLEARING LOOP (v2)
# ═══════════════════════════════════════════════════════════════════════

def mempool_loop(
    engine:         GenesisSettlementEngine,
    poll_interval:  float = 1.0,
    max_cycles:     Optional[int] = None,
    compress_batch: bool = True,
    compress_min:   int  = 3,          # min txns needed to trigger compression
):
    """
    Main clearing loop with optional compression pass.

    compress_batch=True:  batch pending txns are netted before settling.
    compress_min:         skip compression if fewer txns than this threshold.
    """
    mempool = engine.mempool
    cycle   = 0

    log.info("⚡ OMEGA GENESIS v2 — CLEARING ENGINE STARTED")
    log.info(f"   Pipeline: {engine.router.describe()}")

    while True:
        cycle += 1
        if max_cycles and cycle > max_cycles:
            break

        sort_mempool(mempool)
        batch = list(mempool.pending_transactions)

        if not batch:
            if max_cycles is None:
                time.sleep(poll_interval)
            continue

        # ── optional: run settlement compression on this batch ────────
        if compress_batch and len(batch) >= compress_min:
            # convert all to USD first
            for tx in batch:
                engine.fx.convert_tx(tx)

            compressed, originals = engine.compression.compress(batch)

            # remove compressed originals from mempool
            for tx in originals:
                if tx in mempool.pending_transactions:
                    mempool.pending_transactions.remove(tx)
                mempool.settled.add(tx.id)   # marked as resolved via netting

            # queue net settlements instead
            for net_tx in compressed:
                ingest_transaction(mempool, net_tx)

            # re-sort after injection
            sort_mempool(mempool)
            batch = list(mempool.pending_transactions)

        # ── settle each item ──────────────────────────────────────────
        for tx in batch:
            # FX convert if not yet done
            if tx.amount_usd == 0:
                engine.fx.convert_tx(tx)

            valid, reason = validate(tx)
            if not valid:
                tx.status = TxStatus.FRAUD if "FRAUD" in reason else TxStatus.REJECTED
                mempool.pending_transactions.remove(tx)
                mempool.rejected.append(tx)
                log.warning(f"[REJECT] {tx.id[:8]}… — {reason}")
                continue

            tx.status = TxStatus.PROCESSING
            mempool.processing.add(tx.id)
            mempool.pending_transactions.remove(tx)

            success, stage = engine.execute_settlement(tx)

            if success:
                tx.status = TxStatus.SETTLED
                mempool.settled.add(tx.id)
            else:
                tx.status = TxStatus.REJECTED
                mempool.rejected.append(tx)
                log.error(f"[PIPELINE FAIL] {tx.id[:8]}… stopped at {stage}")

            mempool.processing.discard(tx.id)

        engine.snapshot_state()

        if max_cycles is None:
            time.sleep(poll_interval)

    log.info(f"⚡ CLEARING ENGINE STOPPED after {cycle - 1} cycles")


# ═══════════════════════════════════════════════════════════════════════
# SECTION 13 — SMOKE TEST / DEMO
# ═══════════════════════════════════════════════════════════════════════

if __name__ == "__main__":

    print("=" * 70)
    print("  OMEGA GENESIS v2 — FULL SYSTEM SMOKE TEST")
    print("=" * 70)

    # ── build engine ──────────────────────────────────────────────────
    engine = GenesisSettlementEngine(
        initial_balances={
            "ALICE":   5_000.0,
            "BOB":     3_000.0,
            "CHARLIE": 1_000.0,
            "DIANA":   8_000.0,
            "ERNST":   500.0,
        },
        overdraft_limits={
            "ALICE":   2_000.0,   # Alice has a $2k overdraft facility
            "CHARLIE": 500.0,
        },
        insurance_limit=50_000.0,
    )

    mempool = engine.mempool

    print("\n── TEST A: Domestic USD transactions (will be compressed) ──")
    domestic = [
        # circular flow: A→B→C→A for $1000 each → should net to ZERO
        MempoolTransaction(id=str(uuid.uuid4()), from_account="ALICE",   to_account="BOB",     amount=1_000.0, currency="USD"),
        MempoolTransaction(id=str(uuid.uuid4()), from_account="BOB",     to_account="CHARLIE", amount=1_000.0, currency="USD"),
        MempoolTransaction(id=str(uuid.uuid4()), from_account="CHARLIE", to_account="ALICE",   amount=1_000.0, currency="USD"),
        # D→E $500, E→D $200 → net D pays E $300
        MempoolTransaction(id=str(uuid.uuid4()), from_account="DIANA",   to_account="ERNST",   amount=500.0,   currency="USD"),
        MempoolTransaction(id=str(uuid.uuid4()), from_account="ERNST",   to_account="DIANA",   amount=200.0,   currency="USD"),
    ]
    for tx in domestic:
        ingest_transaction(mempool, tx)

    print("\n── TEST B: Cross-border FX transactions ───────────────────")
    external_payloads = [
        {"from": "ALICE",   "to": "BOB",     "amount": "500",    "currency": "EUR", "reason": "INVOICE_PAY"},
        {"from": "DIANA",   "to": "CHARLIE", "amount": "50000",  "currency": "JPY", "reason": "FX_TRANSFER"},
        {"from": "BOB",     "to": "ERNST",   "amount": "300",    "currency": "GBP", "reason": "WIRE"},
    ]
    for payload in external_payloads:
        tx = engine.gateway.ingest("SWIFT", payload)
        ingest_transaction(mempool, tx)

    print("\n── TEST C: Overdraft + insurance stress test ───────────────")
    stress = [
        # Charlie only has $1000 but wants to send $1400 → triggers $400 overdraft (limit=$500 ✓)
        MempoolTransaction(id=str(uuid.uuid4()), from_account="CHARLIE", to_account="ALICE",   amount=1_400.0, currency="USD", reason="STRESS_OVERDRAFT"),
        # Ernst only has $500, no overdraft → insurance kicks in
        MempoolTransaction(id=str(uuid.uuid4()), from_account="ERNST",   to_account="BOB",     amount=900.0,  currency="USD", reason="STRESS_INSURANCE"),
        # High fraud score → rejected
        MempoolTransaction(id=str(uuid.uuid4()), from_account="BOB",     to_account="ALICE",   amount=100.0,  currency="USD", fraud_score=0.92),
    ]
    for tx in stress:
        ingest_transaction(mempool, tx)

    print("\n── TEST D: Genesis sovereign injection ─────────────────────")
    genesis_tx = MempoolTransaction(
        id=str(uuid.uuid4()),
        from_account=GENESIS_ACCOUNT,
        to_account="ERNST",
        amount=5_000.0,
        currency="USD",
        reason="GENESIS_LIQUIDITY_INJECTION",
        priority=PRIORITY_GENESIS,
    )
    ingest_transaction(mempool, genesis_tx)

    print(f"\n📥 Total mempool depth: {mempool.depth()}\n")

    # ── run the clearing loop ─────────────────────────────────────────
    mempool_loop(engine, max_cycles=3, compress_batch=True, compress_min=3)

    # ── results ───────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  FINAL STATE")
    print("=" * 70)

    print("\n── ACCOUNT BALANCES ────────────────────────────────────────")
    for acct, bal in sorted(engine.balances.items()):
        print(f"  {acct:<30} ${bal:>14,.2f}")

    print("\n── MEMPOOL STATS ───────────────────────────────────────────")
    for k, v in mempool.stats().items():
        print(f"  {k:<22} {v}")

    print("\n── LIQUIDITY REPORT ────────────────────────────────────────")
    for k, v in engine.liquidity.report().items():
        print(f"  {k:<22} ${v:>12,.2f}")

    print("\n── INSURANCE REPORT ────────────────────────────────────────")
    for k, v in engine.insurance.report().items():
        print(f"  {k:<22} {v}")

    print("\n── FX CONVERSIONS ──────────────────────────────────────────")
    for entry in engine.fx.conversion_log:
        print(f"  {entry['currency']} {entry['amount']:.2f} → ${entry['amount_usd']:.2f} USD  "
              f"(rate {entry['rate']})")

    print("\n── COMPRESSION RUNS ────────────────────────────────────────")
    for run in engine.compression.compression_runs:
        print(f"  {run['ts'][:19]}  "
              f"{run['gross_txns']} txns → {run['net_txns']} net  "
              f"({run['compression_pct']}% saved)")

    print("\n── OVERDRAFT EXPOSURE ──────────────────────────────────────")
    if engine.overdraft.overdraft_log:
        for entry in engine.overdraft.overdraft_log:
            print(f"  {entry['account']:<20} shortfall=${entry['shortfall']:.2f}")
    else:
        print("  None")

    print("\n── ANOMALY REPORT ──────────────────────────────────────────")
    anomalies = engine.classify_anomalies()
    if anomalies:
        for a in anomalies:
            drift = f"  drift=${a['drift']}" if 'drift' in a else ""
            print(f"  {a['account']:<25} {a['type'].value}{drift}")
    else:
        print("  ✓ No anomalies detected")

    print(f"\n  Ledger entries written : {len(engine.ledger_log)}")
    print(f"  Snapshots taken        : {len(engine.snapshots)}")
    print(f"  Consensus decisions    : {len(engine.consensus.decisions)}")
    print(f"  Gateway ingestions     : {len(engine.gateway.ingestion_log)}")
    print()
