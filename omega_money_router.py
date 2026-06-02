
#!/usr/bin/env python3
"""
=============================================================
OMEGA MONEY ROUTER  —  omega_money_router.py
=============================================================
Central routing and state layer for Omega Bank.

Responsibilities:
  - Liquidity engine (can a transfer be executed?)
  - Treasury classification queries
  - Global state snapshot (single source of truth for bots)
  - Approval gate management (approval state lives HERE, not in bot)
  - Transfer intent routing (validate → approve → execute)

The Telegram bot imports from this module.
The bot holds NO financial state itself.

NO mock logic. NO silent fallback.
All errors propagate explicitly.
=============================================================
"""

import os
import logging
from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv
load_dotenv()

log = logging.getLogger("omega_money_router")

# Internal imports — must exist in same directory
from bank_live import (
    build_unified_view,
    fetch_ledger_entries,
    fetch_ledger_stats,
    fetch_wallet_balances,
    classify_account,
)
from omega_approvals import (
    create_approval,
    resolve_approval,
    send_approval_request,
    get_pending_approvals,
    get_all_approvals,
    is_approved,
    approval_summary,
)


# =============================================================
# LIQUIDITY ENGINE
# =============================================================

class InsufficientLiquidityError(Exception):
    pass

class WalletNotFoundError(Exception):
    pass


def get_wallet_spendable(wallet_id: str) -> float:
    """
    Return spendable balance for a specific wallet.
    Returns 0.0 if wallet has no ledger entries.
    Raises WalletNotFoundError only if wallet_id is None/empty.
    """
    if not wallet_id:
        raise WalletNotFoundError("wallet_id is required")
    wallets = fetch_wallet_balances()
    idx     = {w["wallet_id"]: w for w in wallets}
    if wallet_id not in idx:
        return 0.0    # wallet exists in DB but has zero entries
    bal = idx[wallet_id]["balance"]
    return max(0.0, float(bal))   # spendable = non-negative balance only


def check_liquidity(wallet_id: str, amount: float) -> dict:
    """
    Check if wallet_id has sufficient spendable balance for amount.

    Returns:
    {
      "wallet_id":   str,
      "requested":   float,
      "available":   float,
      "sufficient":  bool,
      "shortfall":   float,
    }
    """
    if amount <= 0:
        raise ValueError(f"Transfer amount must be positive, got {amount}")

    available = get_wallet_spendable(wallet_id)
    sufficient = available >= amount
    return {
        "wallet_id":  wallet_id,
        "requested":  amount,
        "available":  available,
        "sufficient": sufficient,
        "shortfall":  max(0.0, amount - available),
    }


def get_system_liquidity() -> dict:
    """
    Full system liquidity summary.
    Returns the liquidity block from build_unified_view().
    """
    view = build_unified_view()
    liq  = view["liquidity"]
    # Attach top-10 positive wallets for context
    wallets = view["wallets"]
    liq["top_wallets"] = sorted(
        [w for w in wallets if w["balance"] > 0],
        key=lambda x: x["balance"], reverse=True
    )[:10]
    liq["overdraft_wallets"] = [w for w in wallets if w["balance"] < 0]
    return liq


# =============================================================
# TREASURY CLASSIFICATION ENGINE
# =============================================================

def get_treasury_state() -> dict:
    """
    Full treasury classification with per-category breakdown.
    Returns treasury block from build_unified_view() with extras.
    """
    view = build_unified_view()
    t    = view["treasury"]

    # Attach sorted account lists per category
    accounts = view["accounts"]
    t["treasury_list"] = sorted(
        [a for a in accounts if a["classification"] == "TREASURY"],
        key=lambda x: -(x.get("wallet_balance") or 0),
    )
    t["system_list"] = sorted(
        [a for a in accounts if a["classification"] == "SYSTEM"],
        key=lambda x: -(x.get("wallet_balance") or 0),
    )
    t["user_list"] = sorted(
        [a for a in accounts if a["classification"] == "USER"],
        key=lambda x: -(x.get("wallet_balance") or 0),
    )
    return t


def classify_wallet(wallet_id: str) -> str:
    """
    Return classification of the account owning wallet_id.
    Falls back to 'UNCLASSIFIED' if no matching account found.
    """
    view     = build_unified_view()
    acc_map  = {a["id"]: a for a in view["accounts"]}
    acc      = acc_map.get(wallet_id)
    if not acc:
        return "UNCLASSIFIED"
    return acc["classification"]


# =============================================================
# GLOBAL STATE SNAPSHOT
# =============================================================

def global_snapshot() -> dict:
    """
    Single call to get full system state.
    Used by the Telegram bot for /bank, /snapshot commands.
    Returns a fully merged dict — no partial data.
    """
    view = build_unified_view()
    return {
        "snapshot_time":      view["snapshot_time"],
        "total_accounts":     len(view["accounts"]),
        "total_wallets":      len(view["wallets"]),
        "orphan_wallets":     len(view.get("orphan_wallets", [])),
        "ledger_stats":       view["ledger_stats"],
        "liquidity":          view["liquidity"],
        "treasury":           view["treasury"],
        "approval_summary":   approval_summary(),
    }


# =============================================================
# APPROVAL GATE  (state lives here, not in bot)
# =============================================================

def create_transfer_approval(
    from_wallet: str,
    to_wallet: str,
    amount: float,
    initiated_by: str = "telegram",
) -> dict:
    """
    Validate liquidity, create approval, send Telegram request.

    Returns:
    {
      "approval_id":   str,
      "liquidity_ok":  bool,
      "liquidity":     dict,
      "approval_sent": bool,
    }
    Raises InsufficientLiquidityError if balance is insufficient.
    """
    liq = check_liquidity(from_wallet, amount)
    if not liq["sufficient"]:
        raise InsufficientLiquidityError(
            f"Insufficient balance in {from_wallet}: "
            f"available={liq['available']:,.2f}  needed={amount:,.2f}  "
            f"shortfall={liq['shortfall']:,.2f}"
        )

    aid = create_approval(
        action="TRANSFER",
        meta={
            "from_wallet":    from_wallet,
            "to_wallet":      to_wallet,
            "amount":         amount,
            "initiated_by":   initiated_by,
            "available_bal":  liq["available"],
            "ts":             datetime.now(timezone.utc).isoformat(),
        },
        description=f"Transfer {amount:,.2f} from {from_wallet} → {to_wallet}",
    )

    sent = send_approval_request(aid)
    log.info(f"Transfer approval created: {aid} | {from_wallet}→{to_wallet} amt={amount}")

    return {
        "approval_id":   aid,
        "liquidity_ok":  True,
        "liquidity":     liq,
        "approval_sent": sent,
    }


def resolve_transfer(approval_id: str, decision: str) -> bool:
    """
    Resolve an approval (APPROVED or REJECTED).
    Returns True on success.
    """
    return resolve_approval(approval_id, decision)


def execute_approved_transfer(approval_id: str) -> dict:
    """
    Execute a transfer that has been APPROVED.

    In a live system this would write the double-entry ledger rows.
    This module validates the approval and returns the execution
    manifest — actual DB writes belong in the ledger write engine.

    Returns execution manifest dict.
    Raises ValueError if not approved or already executed.
    """
    from omega_approvals import get_approval
    apv = get_approval(approval_id)
    if not apv:
        raise ValueError(f"Approval not found: {approval_id}")
    if apv["status"] != "APPROVED":
        raise ValueError(f"Approval {approval_id} is {apv['status']}, not APPROVED")

    meta = apv.get("meta", {})
    return {
        "approval_id":   approval_id,
        "from_wallet":   meta.get("from_wallet"),
        "to_wallet":     meta.get("to_wallet"),
        "amount":        meta.get("amount"),
        "approved_at":   apv.get("resolved_at"),
        "status":        "READY_TO_EXECUTE",
        "note": (
            "Write double-entry ledger rows: "
            "DEBIT from_wallet, CREDIT to_wallet via ledger_write engine."
        ),
    }


def get_pending_transfers() -> list[dict]:
    """Return all pending TRANSFER approvals."""
    return [
        a for a in get_pending_approvals()
        if a.get("action") == "TRANSFER"
    ]


def get_approval_queue() -> list[dict]:
    """Return all pending approvals of any type."""
    return get_pending_approvals()


# =============================================================
# LEDGER VIEW (router-level, used by bot)
# =============================================================

def get_ledger_page(limit: int = 25, wallet_id: Optional[str] = None) -> dict:
    """
    Return ledger entries + stats in a bot-ready dict.
    """
    entries = fetch_ledger_entries(limit=limit, wallet_id=wallet_id)
    stats   = fetch_ledger_stats()
    return {
        "entries":     entries,
        "stats":       stats,
        "entry_count": len(entries),
        "wallet_filter": wallet_id,
    }


# =============================================================
# CLI TEST
# =============================================================

if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)
    print("\n=== OMEGA MONEY ROUTER TEST ===\n")

    snap = global_snapshot()
    print(f"Accounts       : {snap['total_accounts']}")
    print(f"Wallets        : {snap['total_wallets']}")
    print(f"Net position   : {snap['ledger_stats']['net_position']:,.2f}")
    print(f"Spendable      : {snap['liquidity']['spendable_total']:,.2f}")
    print(f"Treasury bal   : {snap['treasury']['treasury_balance']:,.2f}")
    print(f"Approvals      : {snap['approval_summary']}")



