"""
OMEGA GENESIS REAL-TIME TRANSACTION CLEARING MEMPOOL
A simplified Visa/Stripe-style clearing network core.
"""

import time
import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from enum import Enum

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("OmegaGenesis")

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

GENESIS_ACCOUNT = "OMEGA_SYSTEM_TREASURY"

PRIORITY_GENESIS   = 0   # critical / genesis-initiated
PRIORITY_NORMAL    = 1   # standard transactions
PRIORITY_BATCH     = 2   # batch settlement
PRIORITY_BACKGROUND = 3  # reconciliation / housekeeping

FRAUD_THRESHOLD = 0.85


# ─────────────────────────────────────────────
# ENUMS
# ─────────────────────────────────────────────

class TxStatus(str, Enum):
    QUEUED     = "QUEUED"
    PROCESSING = "PROCESSING"
    SETTLED    = "SETTLED"
    REJECTED   = "REJECTED"
    FRAUD      = "FRAUD"


class AnomalyType(str, Enum):
    GHOST_LEDGER_ACCOUNT    = "GHOST_LEDGER_ACCOUNT"
    BANK_ONLY_ACCOUNT       = "BANK_ONLY_ACCOUNT"
    LEDGER_ONLY_ACCOUNT     = "LEDGER_ONLY_ACCOUNT"
    FILE_SYSTEM_ORPHAN      = "FILE_SYSTEM_ORPHAN"
    DOUBLE_ENTRY_IMBALANCE  = "DOUBLE_ENTRY_IMBALANCE"
    GENESIS_MISMATCH        = "GENESIS_MISMATCH"


# ─────────────────────────────────────────────
# TRANSACTION MODEL
# ─────────────────────────────────────────────

@dataclass
class MempoolTransaction:
    id: str
    from_account: str
    to_account: str
    amount: float
    currency: str = "USD"
    priority: int = PRIORITY_NORMAL
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: TxStatus = TxStatus.QUEUED
    fraud_score: float = 0.0
    reason: str = "TRANSFER"

    def hash(self) -> str:
        raw = f"{self.id}:{self.from_account}:{self.to_account}:{self.amount}:{self.timestamp}"
        return hashlib.sha256(raw.encode()).hexdigest()


# ─────────────────────────────────────────────
# MEMPOOL
# ─────────────────────────────────────────────

class GenesisMempool:
    def __init__(self):
        self.pending_transactions: list[MempoolTransaction] = []
        self.processing: set[str] = set()
        self.settled: set[str] = set()
        self.rejected: list[MempoolTransaction] = []

    def depth(self) -> int:
        return len(self.pending_transactions)

    def stats(self) -> dict:
        return {
            "pending":   len(self.pending_transactions),
            "processing": len(self.processing),
            "settled":   len(self.settled),
            "rejected":  len(self.rejected),
        }


# ─────────────────────────────────────────────
# INGESTION
# ─────────────────────────────────────────────

def ingest_transaction(mempool: GenesisMempool, tx: MempoolTransaction) -> bool:
    """
    Accept a transaction into the mempool.
    Idempotent: silently drops duplicates already in processing/settled.
    """
    if tx.id in mempool.processing or tx.id in mempool.settled:
        log.debug(f"[INGEST] Duplicate dropped: {tx.id}")
        return False

    # Genesis transactions get top priority automatically
    if tx.from_account == GENESIS_ACCOUNT or tx.to_account == GENESIS_ACCOUNT:
        tx.priority = PRIORITY_GENESIS

    mempool.pending_transactions.append(tx)
    log.info(f"[INGEST] Queued tx {tx.id[:8]}… | {tx.from_account} → {tx.to_account} | ${tx.amount:.2f}")
    return True


# ─────────────────────────────────────────────
# FRAUD + VALIDATION GATE
# ─────────────────────────────────────────────

def validate(tx: MempoolTransaction) -> tuple[bool, str]:
    """Returns (is_valid, rejection_reason)."""
    if tx.amount <= 0:
        return False, "INVALID_AMOUNT"
    if tx.fraud_score > FRAUD_THRESHOLD:
        return False, f"FRAUD_SCORE_EXCEEDED ({tx.fraud_score:.2f})"
    if not tx.from_account or not tx.to_account:
        return False, "MISSING_ACCOUNT"
    if tx.from_account == tx.to_account and tx.from_account != GENESIS_ACCOUNT:
        return False, "SELF_TRANSFER"
    return True, "OK"


# ─────────────────────────────────────────────
# SETTLEMENT ENGINE
# ─────────────────────────────────────────────

class GenesisSettlementEngine:
    """
    In-memory settlement engine.
    Replace `balances` with real DB connections in production.
    """

    def __init__(self, initial_balances: Optional[dict] = None):
        self.balances: dict[str, float] = initial_balances or {}
        self.balances.setdefault(GENESIS_ACCOUNT, 1_000_000.0)  # genesis backstop

        self.mempool = GenesisMempool()
        self.ledger_log: list[dict] = []
        self.snapshots: list[dict] = []
        self.anomalies: list[dict] = []

    # ── balance helpers ──────────────────────

    def get_balance(self, account: str) -> float:
        return self.balances.get(account, 0.0)

    def _debit(self, account: str, amount: float):
        self.balances[account] = self.get_balance(account) - amount

    def _credit(self, account: str, amount: float):
        self.balances[account] = self.get_balance(account) + amount

    # ── settlement execution ─────────────────

    def execute_settlement(self, tx: MempoolTransaction) -> bool:
        """
        Double-entry settlement.
        Genesis account is never blocked.
        """
        sender_balance = self.get_balance(tx.from_account)
        is_genesis_tx  = tx.from_account == GENESIS_ACCOUNT

        if not is_genesis_tx and sender_balance < tx.amount:
            drift = tx.amount - sender_balance
            log.warning(f"[SETTLE] Insufficient funds in {tx.from_account}. "
                        f"Drift ${drift:.2f} absorbed by Genesis.")
            # Genesis absorbs the shortfall (drift correction)
            self._credit(tx.from_account, drift)
            self._debit(GENESIS_ACCOUNT, drift)
            self._log_entry(GENESIS_ACCOUNT, tx.from_account, drift, "DRIFT_CORRECTION")

        self._debit(tx.from_account, tx.amount)
        self._credit(tx.to_account, tx.amount)
        self._log_entry(tx.from_account, tx.to_account, tx.amount, tx.reason, tx.hash())

        log.info(f"[SETTLE] ✓ {tx.id[:8]}… | {tx.from_account} → {tx.to_account} | ${tx.amount:.2f}")
        return True

    def _log_entry(self, debit_acct, credit_acct, amount, event_type, tx_hash=""):
        self.ledger_log.append({
            "debit_account":  debit_acct,
            "credit_account": credit_acct,
            "amount":         amount,
            "event_type":     event_type,
            "hash":           tx_hash,
            "created_at":     datetime.now(timezone.utc).isoformat(),
        })

    # ── snapshot ─────────────────────────────

    def snapshot_state(self):
        snap = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "balances":  dict(self.balances),
            "mempool":   self.mempool.stats(),
            "genesis_balance": self.get_balance(GENESIS_ACCOUNT),
        }
        self.snapshots.append(snap)
        log.info(f"[SNAPSHOT] Genesis balance: ${snap['genesis_balance']:,.2f} | "
                 f"Accounts: {len(self.balances)}")
        return snap

    # ── bank/ledger state loaders (stub) ─────

    def load_bank_state(self) -> dict:
        return dict(self.balances)

    def load_ledger_state(self) -> dict:
        net = {}
        for entry in self.ledger_log:
            net[entry["debit_account"]]  = net.get(entry["debit_account"],  0) - entry["amount"]
            net[entry["credit_account"]] = net.get(entry["credit_account"], 0) + entry["amount"]
        return net

    # ── anomaly classification ────────────────

    def classify_anomalies(self, bank_state: dict, ledger_state: dict) -> list[dict]:
        anomalies = []
        all_accounts = set(bank_state) | set(ledger_state)

        for acc in all_accounts:
            b = bank_state.get(acc, None)
            l = ledger_state.get(acc, None)

            if b is not None and l is None:
                anomalies.append({"account": acc, "type": AnomalyType.BANK_ONLY_ACCOUNT})
            elif l is not None and b is None:
                anomalies.append({"account": acc, "type": AnomalyType.LEDGER_ONLY_ACCOUNT})
            elif b is not None and l is not None:
                drift = abs(b - l)
                if drift > 0.0001:
                    atype = (AnomalyType.GENESIS_MISMATCH
                             if acc == GENESIS_ACCOUNT
                             else AnomalyType.DOUBLE_ENTRY_IMBALANCE)
                    anomalies.append({"account": acc, "type": atype, "drift": drift})

        self.anomalies = anomalies
        return anomalies


# ─────────────────────────────────────────────
# PRIORITY SORT
# ─────────────────────────────────────────────

def sort_mempool(mempool: GenesisMempool):
    mempool.pending_transactions.sort(
        key=lambda tx: (tx.priority, tx.timestamp)
    )


# ─────────────────────────────────────────────
# MEMPOOL PROCESSOR LOOP
# ─────────────────────────────────────────────

def mempool_loop(engine: GenesisSettlementEngine, poll_interval: float = 1.0,
                 max_cycles: Optional[int] = None):
    """
    Main clearing loop.
    Runs until max_cycles reached (or forever if None).
    """
    mempool = engine.mempool
    cycle   = 0

    log.info("⚡ OMEGA GENESIS MEMPOOL — CLEARING ENGINE STARTED")

    while True:
        cycle += 1
        if max_cycles and cycle > max_cycles:
            break

        sort_mempool(mempool)

        batch = list(mempool.pending_transactions)

        for tx in batch:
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

            success = engine.execute_settlement(tx)

            if success:
                tx.status = TxStatus.SETTLED
                mempool.settled.add(tx.id)
                mempool.processing.discard(tx.id)

        engine.snapshot_state()

        if max_cycles is None:
            time.sleep(poll_interval)

    log.info(f"⚡ CLEARING ENGINE STOPPED after {cycle - 1} cycles")


# ─────────────────────────────────────────────
# DEMO / SMOKE TEST
# ─────────────────────────────────────────────

if __name__ == "__main__":
    import uuid

    # Seed accounts
    engine = GenesisSettlementEngine(initial_balances={
        "ALICE":   5_000.0,
        "BOB":     2_000.0,
        "CHARLIE": 500.0,
    })

    mempool = engine.mempool

    # Ingest a mix of transactions
    transactions = [
        MempoolTransaction(id=str(uuid.uuid4()), from_account="ALICE",   to_account="BOB",             amount=1_200.0, priority=PRIORITY_NORMAL),
        MempoolTransaction(id=str(uuid.uuid4()), from_account="BOB",     to_account="CHARLIE",         amount=300.0,  priority=PRIORITY_NORMAL),
        MempoolTransaction(id=str(uuid.uuid4()), from_account="CHARLIE", to_account="ALICE",           amount=9_999.0, priority=PRIORITY_NORMAL),   # triggers drift absorption
        MempoolTransaction(id=str(uuid.uuid4()), from_account="ALICE",   to_account="GENESIS_ACCOUNT", amount=-50.0,  priority=PRIORITY_NORMAL),   # invalid amount
        MempoolTransaction(id=str(uuid.uuid4()), from_account="BOB",     to_account="ALICE",           amount=100.0,  fraud_score=0.95),            # fraud
        MempoolTransaction(id=str(uuid.uuid4()), from_account=GENESIS_ACCOUNT, to_account="CHARLIE",  amount=200.0,  priority=PRIORITY_GENESIS),   # genesis injection
    ]

    for tx in transactions:
        ingest_transaction(mempool, tx)

    print(f"\n📥 Mempool depth before processing: {mempool.depth()}\n")

    # Run for 2 cycles then stop
    mempool_loop(engine, max_cycles=2)

    print("\n── FINAL BALANCES ──────────────────────────")
    for acct, bal in sorted(engine.balances.items()):
        print(f"  {acct:<30} ${bal:>12,.2f}")

    print("\n── MEMPOOL STATS ───────────────────────────")
    for k, v in engine.mempool.stats().items():
        print(f"  {k:<20} {v}")

    print("\n── ANOMALY REPORT ──────────────────────────")
    anomalies = engine.classify_anomalies(
        engine.load_bank_state(),
        engine.load_ledger_state()
    )
    if anomalies:
        for a in anomalies:
            print(f"  {a}")
    else:
        print("  ✓ No anomalies detected")

    print(f"\n✅ Ledger entries written: {len(engine.ledger_log)}")
    print(f"✅ Snapshots taken:        {len(engine.snapshots)}")
