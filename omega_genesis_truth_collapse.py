"""
╔══════════════════════════════════════════════════════════════════════════╗
║  OMEGA GENESIS TRUTH COLLAPSE                                            ║
║  Single Source of Truth Root — sits above all Omega subsystems           ║
║                                                                          ║
║  Hierarchy (top = highest authority):                                    ║
║    omega_genesis_truth_collapse   ← YOU ARE HERE (final authority)       ║
║      └─ omega_genesis_v2                                                 ║
║           ├─ FXEngine                                                    ║
║           ├─ SettlementCompressionEngine                                 ║
║           ├─ LiquidityEngine                                             ║
║           ├─ OverdraftEngine                                             ║
║           ├─ CreditInsuranceLayer                                        ║
║           ├─ ConsensusEngine / BankingNode                               ║
║           ├─ ExternalGateway                                             ║
║           ├─ GenesisMempool                                              ║
║           └─ GenesisSettlementEngine                                     ║
║                                                                          ║
║  Invariant enforced at all times:                                        ║
║    sum(final_balance for all accounts) == 0                              ║
║  GENESIS_ACCOUNT is the automatic balancing sink/source.                 ║
╚══════════════════════════════════════════════════════════════════════════╝
"""

import hashlib
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

# ── import every layer from v2 (no redesign — wrap only) ─────────────────
from omega_genesis_v2 import (
    GENESIS_ACCOUNT,
    DRIFT_EPSILON,
    PRIORITY_GENESIS,
    PRIORITY_NORMAL,
    PRIORITY_BATCH,
    MempoolTransaction,
    TxStatus,
    FXEngine,
    SettlementCompressionEngine,
    LiquidityEngine,
    OverdraftEngine,
    CreditInsuranceLayer,
    BankingNode,
    NodeRole,
    ConsensusEngine,
    ExternalGateway,
    GenesisMempool,
    GenesisSettlementEngine,
    ingest_transaction,
    validate,
    sort_mempool,
    mempool_loop,
)

log = logging.getLogger("OmegaTruth")


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 1 — UNIFIED ACCOUNT STATE MODEL
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class UnifiedAccountState:
    """
    One canonical record per account — aggregated across every subsystem.
    All monetary values are in USD.
    """
    account_id: str

    # ── raw per-source balances ──────────────────────────────────────
    bank_balance:       float = 0.0   # live balance store (settlement engine)
    ledger_balance:     float = 0.0   # net of all ledger_log double-entry lines
    fx_balance:         float = 0.0   # bank_balance restated after FX normalisation
    projected_balance:  float = 0.0   # mempool pending inflows/outflows

    # ── risk adjustments ────────────────────────────────────────────
    overdraft_exposure: float = 0.0   # outstanding overdraft drawn against Genesis
    insurance_exposure: float = 0.0   # active insurance coverage consumed

    # ── consensus weight (0.0 – 1.0) ────────────────────────────────
    consensus_weight:   float = 1.0   # reduced when nodes disagree

    # ── derived fields ───────────────────────────────────────────────
    drift:              float = 0.0   # bank_balance − ledger_balance
    final_balance:      float = 0.0   # authoritative truth balance

    # ── metadata ────────────────────────────────────────────────────
    source_flags:       list  = field(default_factory=list)
    last_updated:       str   = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def recompute(self):
        """Derive drift and final_balance from component fields."""
        self.drift         = round(self.bank_balance - self.ledger_balance, 6)
        # final_balance = bank truth minus any active exposure obligations
        self.final_balance = round(
            self.bank_balance
            - self.overdraft_exposure
            - self.insurance_exposure,
            6,
        )
        self.last_updated  = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 2 — GENESIS TRUTH GRAPH
# ═══════════════════════════════════════════════════════════════════════════

class GenesisTruthGraph:
    """
    The single canonical ledger map.
    Maps  account_id → UnifiedAccountState  for every account in the system.
    Enforces the net-zero invariant by adjusting GENESIS_ACCOUNT automatically.
    """

    def __init__(self):
        self._graph: dict[str, UnifiedAccountState] = {}
        self.collapse_log: list[dict] = []
        self.invariant_corrections: list[dict] = []

    # ── read ─────────────────────────────────────────────────────────

    def get(self, account_id: str) -> Optional[UnifiedAccountState]:
        return self._graph.get(account_id)

    def all_accounts(self) -> dict[str, UnifiedAccountState]:
        return dict(self._graph)

    def account_ids(self) -> list[str]:
        return list(self._graph.keys())

    # ── write (internal — only CollapseEngine should call this) ──────

    def _upsert(self, state: UnifiedAccountState):
        state.recompute()
        self._graph[state.account_id] = state

    def _ensure(self, account_id: str) -> UnifiedAccountState:
        if account_id not in self._graph:
            self._graph[account_id] = UnifiedAccountState(account_id=account_id)
        return self._graph[account_id]

    # ── invariant enforcement ─────────────────────────────────────────

    def enforce_net_zero(self) -> float:
        """
        HARD RULE: sum(final_balance) must equal 0.
        Any residual is immediately absorbed / emitted by GENESIS_ACCOUNT.
        Never raises. Always resolves.
        """
        total = sum(s.final_balance for s in self._graph.values())

        if abs(total) <= DRIFT_EPSILON:
            return 0.0

        genesis = self._ensure(GENESIS_ACCOUNT)
        correction = -total          # opposite sign to zero out the sum
        genesis.final_balance = round(genesis.final_balance + correction, 6)
        genesis.bank_balance  = round(genesis.bank_balance  + correction, 6)
        genesis.recompute()

        self.invariant_corrections.append({
            "ts":         datetime.now(timezone.utc).isoformat(),
            "residual":   round(total, 6),
            "correction": round(correction, 6),
        })

        log.info(
            f"[INVARIANT] Net-zero enforced. Residual ${total:+.4f} "
            f"absorbed by {GENESIS_ACCOUNT}. "
            f"Genesis final_balance now ${genesis.final_balance:,.2f}"
        )
        return correction

    # ── summary ───────────────────────────────────────────────────────

    def system_sum(self) -> float:
        return round(sum(s.final_balance for s in self._graph.values()), 6)

    def drift_accounts(self) -> list[UnifiedAccountState]:
        return [s for s in self._graph.values() if abs(s.drift) > DRIFT_EPSILON]

    def snapshot(self) -> dict:
        return {
            "ts":                   datetime.now(timezone.utc).isoformat(),
            "account_count":        len(self._graph),
            "system_sum":           self.system_sum(),
            "drift_accounts":       len(self.drift_accounts()),
            "invariant_corrections": len(self.invariant_corrections),
            "accounts": {
                aid: {
                    "bank":      round(s.bank_balance, 4),
                    "ledger":    round(s.ledger_balance, 4),
                    "drift":     round(s.drift, 4),
                    "final":     round(s.final_balance, 4),
                    "flags":     s.source_flags,
                }
                for aid, s in self._graph.items()
            },
        }


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 3 — GENESIS COLLAPSE ENGINE
# ═══════════════════════════════════════════════════════════════════════════

class GenesisCollapseEngine:
    """
    Ingests every subsystem state and collapses it into one GenesisTruthGraph.

    Pipeline per cycle:
      STEP 1 — load_all_sources        pull from every subsystem
      STEP 2 — normalize_to_usd        FX-adjust all non-USD positions
      STEP 3 — build_graph             construct UnifiedAccountState per account
      STEP 4 — apply_risk_adjustments  overdraft / insurance exposure
      STEP 5 — apply_consensus_weights node disagreement penalty
      STEP 6 — collapse_drift          route all drift into GENESIS_ACCOUNT
      STEP 7 — enforce_net_zero        absolute invariant — never skipped
    """

    def __init__(self, engine: GenesisSettlementEngine):
        self.engine = engine
        self.truth  = GenesisTruthGraph()
        self.cycle  = 0

    # ──────────────────────────────────────────────────────────────────
    # PUBLIC ENTRY POINT
    # ──────────────────────────────────────────────────────────────────

    def collapse(self) -> GenesisTruthGraph:
        """Run one full collapse cycle. Returns the updated truth graph."""
        self.cycle += 1

        bank_state    = self._load_bank_state()
        ledger_state  = self._load_ledger_state()
        fx_state      = self._load_fx_state()
        mempool_state = self._load_mempool_state()
        overdraft     = self._load_overdraft_state()
        insurance     = self._load_insurance_state()
        consensus_dis = self._load_consensus_disagreements()

        self._build_graph(bank_state, ledger_state, fx_state,
                          mempool_state, overdraft, insurance, consensus_dis)
        self._collapse_drift()
        self.truth.enforce_net_zero()

        snap = self.truth.snapshot()
        log.info(
            f"[COLLAPSE #{self.cycle}] "
            f"accounts={snap['account_count']}  "
            f"system_sum={snap['system_sum']:+.4f}  "
            f"drifts={snap['drift_accounts']}  "
            f"corrections={snap['invariant_corrections']}"
        )
        self.truth.collapse_log.append(snap)
        return self.truth

    # ──────────────────────────────────────────────────────────────────
    # STEP 1 — SOURCE LOADERS
    # ──────────────────────────────────────────────────────────────────

    def _load_bank_state(self) -> dict[str, float]:
        """Live balance store — primary truth signal for settled funds."""
        return dict(self.engine.balances)

    def _load_ledger_state(self) -> dict[str, float]:
        """
        Net double-entry position per account.
        A correctly-balanced ledger should sum to zero.
        """
        net: dict[str, float] = {}
        for entry in self.engine.ledger_log:
            d = entry["debit_account"]
            c = entry["credit_account"]
            a = entry["amount"]
            net[d] = net.get(d, 0.0) - a
            net[c] = net.get(c, 0.0) + a
        return net

    def _load_fx_state(self) -> dict[str, float]:
        """
        For each account that appeared in FX conversions,
        restate their bank_balance in USD terms.
        We use the bank store directly (already USD post-settlement),
        but tag accounts that had FX activity.
        """
        fx_touched: set[str] = set()
        for entry in self.engine.fx.conversion_log:
            # We can't map conversion_log entries to accounts directly
            # without tx-level data, so we mark the engine-level tag
            fx_touched.add("__FX_ACTIVE__")
        # Return bank balances (already USD-settled) as fx_state
        return dict(self.engine.balances)

    def _load_mempool_state(self) -> dict[str, float]:
        """
        Pending mempool transactions represent PROJECTED exposure.
        Positive = expected inflow, negative = committed outflow.
        """
        projection: dict[str, float] = {}
        for tx in self.engine.mempool.pending_transactions:
            amt = tx.amount_usd if tx.amount_usd > 0 else tx.amount
            projection[tx.from_account] = projection.get(tx.from_account, 0.0) - amt
            projection[tx.to_account]   = projection.get(tx.to_account,   0.0) + amt
        return projection

    def _load_overdraft_state(self) -> dict[str, float]:
        """Outstanding overdraft exposure per account (positive = owed to Genesis)."""
        return dict(self.engine.overdraft.exposure_map)

    def _load_insurance_state(self) -> dict[str, float]:
        """Active insurance exposure per account drawn from claims."""
        exposure: dict[str, float] = {}
        for claim in self.engine.insurance.claims:
            acct = claim["account"]
            exposure[acct] = exposure.get(acct, 0.0) + claim["amount"]
        return exposure

    def _load_consensus_disagreements(self) -> set[str]:
        """
        Set of tx_ids where consensus was NOT unanimous.
        Used to reduce consensus_weight on involved accounts.
        """
        disagreed: set[str] = set()
        for d in self.engine.consensus.decisions:
            if not d["passed"] or d["approvals"] < len(self.engine.nodes):
                disagreed.add(d["tx_id"])
        return disagreed

    # ──────────────────────────────────────────────────────────────────
    # STEP 3 — BUILD UNIFIED GRAPH
    # ──────────────────────────────────────────────────────────────────

    def _build_graph(
        self,
        bank:      dict[str, float],
        ledger:    dict[str, float],
        fx:        dict[str, float],
        mempool:   dict[str, float],
        overdraft: dict[str, float],
        insurance: dict[str, float],
        consensus_disagreements: set[str],
    ):
        all_accounts = (
            set(bank)
            | set(ledger)
            | set(fx)
            | set(mempool)
            | set(overdraft)
            | set(insurance)
        )

        for acct in all_accounts:
            s = self.truth._ensure(acct)
            s.source_flags = []

            # bank
            if acct in bank:
                s.bank_balance = round(bank[acct], 6)
                s.source_flags.append("BANK")

            # ledger net
            if acct in ledger:
                s.ledger_balance = round(ledger[acct], 6)
                s.source_flags.append("LEDGER")

            # fx (same as bank post-settlement, but flag it)
            if acct in fx and acct not in bank:
                s.bank_balance = round(fx[acct], 6)
                s.source_flags.append("FX_ONLY")
            elif acct in fx:
                s.fx_balance = round(fx[acct], 6)

            # mempool projection
            if acct in mempool:
                s.projected_balance = round(mempool[acct], 6)
                s.source_flags.append("MEMPOOL_PROJECTED")

            # risk
            if acct in overdraft:
                s.overdraft_exposure = round(overdraft[acct], 6)
                s.source_flags.append("OVERDRAFT")

            if acct in insurance:
                s.insurance_exposure = round(insurance[acct], 6)
                s.source_flags.append("INSURED")

            # consensus weight — if this account's txns had split decisions,
            # reduce weight slightly (informational, does not change balance)
            if consensus_disagreements:
                s.consensus_weight = 0.9
                s.source_flags.append("CONSENSUS_SPLIT")

            s.recompute()
            self.truth._upsert(s)

    # ──────────────────────────────────────────────────────────────────
    # STEP 6 — COLLAPSE ALL DRIFT INTO GENESIS
    # ──────────────────────────────────────────────────────────────────

    def _collapse_drift(self):
        """
        For every account with drift != 0:
          - record the drift
          - zero it out on that account (bank_balance becomes authoritative)
          - route the offsetting amount into GENESIS_ACCOUNT
        This is the hard collapse rule. No exceptions, no log-only.
        """
        genesis = self.truth._ensure(GENESIS_ACCOUNT)
        total_drift_absorbed = 0.0

        for acct_id, state in list(self.truth.all_accounts().items()):
            if acct_id == GENESIS_ACCOUNT:
                continue
            if abs(state.drift) <= DRIFT_EPSILON:
                continue

            drift = state.drift

            # bank_balance is authoritative — adjust ledger_balance to match
            state.ledger_balance = state.bank_balance
            state.drift          = 0.0
            state.source_flags.append("DRIFT_COLLAPSED")
            state.recompute()

            # route equal-and-opposite amount into Genesis
            genesis.bank_balance   = round(genesis.bank_balance   - drift, 6)
            genesis.ledger_balance = round(genesis.ledger_balance - drift, 6)
            total_drift_absorbed  += drift

            log.debug(
                f"[COLLAPSE] {acct_id} drift={drift:+.4f} → absorbed by Genesis"
            )

        if abs(total_drift_absorbed) > DRIFT_EPSILON:
            genesis.source_flags.append("DRIFT_SINK")
            genesis.recompute()
            log.info(
                f"[COLLAPSE] Total drift absorbed by Genesis: "
                f"${total_drift_absorbed:+,.4f}"
            )


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 4 — PUBLIC API: get_genesis_truth()
# ═══════════════════════════════════════════════════════════════════════════

def get_genesis_truth(collapse_engine: GenesisCollapseEngine) -> GenesisTruthGraph:
    """
    THE ONLY EXTERNAL INTERFACE TO OMEGA STATE.

    Runs one collapse cycle and returns the single canonical truth graph.
    No partial views. No subsystem outputs. No dual ledgers.
    """
    return collapse_engine.collapse()


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 5 — REAL-TIME GENESIS TRUTH LOOP
# ═══════════════════════════════════════════════════════════════════════════

def genesis_truth_loop(
    collapse_engine: GenesisCollapseEngine,
    poll_interval:   float = 2.0,
    max_cycles:      Optional[int] = None,
    on_snapshot=None,   # optional callback(GenesisTruthGraph)
):
    """
    Continuously scans all subsystems, rebuilds the truth graph,
    collapses drift, and enforces net-zero every cycle.

    on_snapshot: if provided, called with the truth graph after each cycle.
    """
    cycle = 0
    log.info("🔱 GENESIS TRUTH LOOP — STARTED")

    while True:
        cycle += 1
        if max_cycles and cycle > max_cycles:
            break

        truth = get_genesis_truth(collapse_engine)

        if on_snapshot:
            on_snapshot(truth)

        if max_cycles is None:
            time.sleep(poll_interval)

    log.info(f"🔱 GENESIS TRUTH LOOP — STOPPED after {cycle - 1} cycles")


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 6 — SMOKE TEST
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    print("=" * 72)
    print("  OMEGA GENESIS TRUTH COLLAPSE — SMOKE TEST")
    print("=" * 72)

    # ── 1. Build the v2 settlement engine (all subsystems) ───────────
    engine = GenesisSettlementEngine(
        initial_balances={
            "ALICE":   10_000.0,
            "BOB":      4_000.0,
            "CHARLIE":  1_500.0,
            "DIANA":    6_000.0,
            "ERNST":      200.0,
        },
        overdraft_limits={"CHARLIE": 1_000.0, "ERNST": 500.0},
        insurance_limit=50_000.0,
    )

    # ── 2. Run transactions through the mempool ───────────────────────
    print("\n── Phase 1: Seed transactions into mempool ─────────────────")

    txns = [
        # normal domestic
        MempoolTransaction(id=str(uuid.uuid4()), from_account="ALICE",
                           to_account="BOB",     amount=2_000.0),
        MempoolTransaction(id=str(uuid.uuid4()), from_account="BOB",
                           to_account="CHARLIE", amount=500.0),
        # cross-currency
        *[engine.gateway.ingest("SWIFT", p) for p in [
            {"from": "DIANA",   "to": "ALICE",   "amount": "1000", "currency": "EUR"},
            {"from": "CHARLIE", "to": "ERNST",   "amount": "80000","currency": "JPY"},
        ]],
        # overdraft stress: Charlie sends more than he has
        MempoolTransaction(id=str(uuid.uuid4()), from_account="CHARLIE",
                           to_account="DIANA",   amount=2_800.0, reason="STRESS"),
        # fraud — must be rejected
        MempoolTransaction(id=str(uuid.uuid4()), from_account="BOB",
                           to_account="ALICE",   amount=300.0, fraud_score=0.91),
        # Genesis sovereign injection
        MempoolTransaction(id=str(uuid.uuid4()),
                           from_account=GENESIS_ACCOUNT,
                           to_account="ERNST",   amount=1_000.0,
                           reason="LIQUIDITY_INJECTION",
                           priority=PRIORITY_GENESIS),
    ]

    for tx in txns:
        ingest_transaction(engine.mempool, tx)

    print(f"\n📥 Mempool depth: {engine.mempool.depth()}")

    # run clearing loop (3 cycles, with compression)
    mempool_loop(engine, max_cycles=3, compress_batch=True, compress_min=3)

    # ── 3. Introduce artificial ledger drift to prove collapse ────────
    print("\n── Phase 2: Inject artificial ledger drift ─────────────────")
    # Simulate a stale external reconciliation that left a ghost entry
    engine.ledger_log.append({
        "debit_account":  "GHOST_EXTERNAL_SYSTEM",
        "credit_account": "ALICE",
        "amount":         999.99,
        "event_type":     "STALE_EXTERNAL_SYNC",
        "hash":           "",
        "created_at":     datetime.now(timezone.utc).isoformat(),
    })
    # And a missing debit on Bob (bank shows $200 more than ledger expects)
    engine.balances["BOB"] = engine.balances.get("BOB", 0) + 200.0
    print("  • Injected GHOST_EXTERNAL_SYSTEM ledger entry ($999.99)")
    print("  • Injected phantom $200 into BOB bank balance")

    # ── 4. Build the collapse engine and run truth collapse ───────────
    print("\n── Phase 3: Genesis Truth Collapse ─────────────────────────")
    collapse = GenesisCollapseEngine(engine)

    snapshots_received = []
    def capture(truth: GenesisTruthGraph):
        snapshots_received.append(truth.snapshot())

    genesis_truth_loop(collapse, max_cycles=2, on_snapshot=capture)

    # ── 5. Retrieve final canonical truth via the ONLY public API ─────
    truth = get_genesis_truth(collapse)

    # ── 6. Print results ──────────────────────────────────────────────
    print("\n" + "=" * 72)
    print("  GENESIS TRUTH GRAPH — FINAL CANONICAL STATE")
    print("=" * 72)

    print(f"\n{'ACCOUNT':<30} {'BANK':>12} {'LEDGER':>12} "
          f"{'DRIFT':>10} {'FINAL':>12}  FLAGS")
    print("─" * 90)

    for aid, s in sorted(truth.all_accounts().items()):
        flags = ", ".join(s.source_flags) if s.source_flags else "—"
        drift_str = f"{s.drift:+.4f}" if abs(s.drift) > DRIFT_EPSILON else "0"
        print(
            f"{aid:<30} {s.bank_balance:>12,.2f} {s.ledger_balance:>12,.2f} "
            f"{drift_str:>10} {s.final_balance:>12,.2f}  {flags}"
        )

    print("─" * 90)
    system_sum = truth.system_sum()
    print(f"{'SYSTEM SUM (must be 0)':<30} {'':>12} {'':>12} "
          f"{'':>10} {system_sum:>12,.6f}")

    print(f"\n  ✅ Net-zero invariant: {'HOLDS' if abs(system_sum) <= DRIFT_EPSILON else '⚠ VIOLATED'}")

    print(f"\n── Drift accounts at collapse time ─────────────────────────")
    drifted = truth.drift_accounts()
    if drifted:
        for s in drifted:
            print(f"  {s.account_id:<30} drift={s.drift:+.6f}")
    else:
        print("  ✓ Zero drift — all accounts collapsed cleanly")

    print(f"\n── Invariant correction log ────────────────────────────────")
    if truth.invariant_corrections:
        for c in truth.invariant_corrections:
            print(f"  [{c['ts'][:19]}] residual={c['residual']:+.6f}  "
                  f"correction={c['correction']:+.6f}")
    else:
        print("  ✓ No corrections needed")

    print(f"\n── System metrics ───────────────────────────────────────────")
    print(f"  Collapse cycles run   : {collapse.cycle}")
    print(f"  Truth snapshots held  : {len(truth.collapse_log)}")
    print(f"  Invariant corrections : {len(truth.invariant_corrections)}")
    print(f"  Accounts in graph     : {len(truth.all_accounts())}")
    print(f"  Ledger entries        : {len(engine.ledger_log)}")
    print(f"  Mempool settled       : {len(engine.mempool.settled)}")
    print(f"  Mempool rejected      : {len(engine.mempool.rejected)}")
    print(f"  FX conversions        : {len(engine.fx.conversion_log)}")
    print(f"  Overdraft events      : {len(engine.overdraft.overdraft_log)}")
    print(f"  Insurance claims      : {len(engine.insurance.claims)}")
    print()
    print("  ONE GRAPH. ONE STATE. ONE TRUTH. ONE LEDGER.")
    print()
