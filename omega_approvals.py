#!/usr/bin/env python3
"""
=============================================================
OMEGA APPROVAL GATE SYSTEM
=============================================================
All sensitive actions (transfers, git pushes, SaaS builds)
require explicit approval before execution.

Flow:
  1. Event detected
  2. create_approval() registers the request
  3. Telegram sends Approve / Reject inline buttons
  4. Admin taps a button → resolve_approval() called
  5. Caller checks resolution before executing

Can be used from:
  - omega_ceo_telegram.py  (Telegram bot callbacks)
  - omega_watcher.py       (file change events)
  - Any future pipeline module
=============================================================
"""

import os
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional
from dotenv import load_dotenv
import requests

load_dotenv()
log = logging.getLogger("omega_approvals")

# =============================================================
# CONFIG
# =============================================================

BOT_TOKEN     = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID       = os.getenv("TELEGRAM_CHAT_ID",   "")

# State file for persistence across restarts
STATE_FILE    = os.path.expanduser("~/.omega_approvals.json")

# Approval timeout in seconds (default 30 min)
APPROVAL_TTL  = int(os.getenv("APPROVAL_TTL_SECONDS", "1800"))


# =============================================================
# ACTION REGISTRY (what types of actions exist)
# =============================================================

ACTION_TYPES = {
    "TRANSFER":    "💸 Fund Transfer",
    "GIT_PUSH":    "📤 Git Push",
    "SAAS_BUILD":  "🚀 SaaS Build",
    "FILE_DELETE": "🗑️ File Deletion",
    "CONFIG_EDIT": "⚙️ Config Edit",
    "CUSTOM":      "🔧 Custom Action",
}


# =============================================================
# STATE MANAGEMENT
# =============================================================

def _load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            log.error(f"Approval state load error: {e}")
    return {}


def _save_state(state: dict):
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2, default=str)
    except Exception as e:
        log.error(f"Approval state save error: {e}")


# In-memory cache (also backed to disk)
_approvals: dict = _load_state()


def _sync():
    """Flush in-memory state to disk."""
    _save_state(_approvals)


# =============================================================
# CORE API
# =============================================================

def create_approval(
    action: str,
    meta: dict,
    description: str = "",
    auto_expire: bool = True,
) -> str:
    """
    Register a new approval request.

    Args:
        action:       One of ACTION_TYPES keys, or any string
        meta:         Dict of action details (amounts, paths, etc.)
        description:  Human-readable summary
        auto_expire:  Whether this approval should expire

    Returns:
        approval_id (str) — pass this back to resolve_approval()
    """
    aid = f"APV-{uuid.uuid4().hex[:8].upper()}"

    _approvals[aid] = {
        "id":          aid,
        "action":      action,
        "meta":        meta,
        "description": description or ACTION_TYPES.get(action, action),
        "status":      "PENDING",
        "created_at":  datetime.now(timezone.utc).isoformat(),
        "resolved_at": None,
        "expires_at":  (
            datetime.now(timezone.utc).timestamp() + APPROVAL_TTL
            if auto_expire else None
        ),
    }

    _sync()
    log.info(f"Approval created: {aid} | {action} | {json.dumps(meta, default=str)[:80]}")
    return aid


def resolve_approval(aid: str, decision: str) -> bool:
    """
    Resolve an approval as APPROVED or REJECTED.

    Returns True if found and updated, False if not found.
    """
    if aid not in _approvals:
        log.warning(f"Approval not found: {aid}")
        return False

    decision = decision.upper()
    if decision not in ("APPROVED", "REJECTED"):
        log.error(f"Invalid decision: {decision}")
        return False

    _approvals[aid]["status"]      = decision
    _approvals[aid]["resolved_at"] = datetime.now(timezone.utc).isoformat()
    _sync()

    log.info(f"Approval {aid} → {decision}")
    return True


def get_approval(aid: str) -> Optional[dict]:
    """Fetch a single approval record."""
    return _approvals.get(aid)


def is_approved(aid: str) -> bool:
    """Quick check: is this approval in APPROVED status?"""
    apv = _approvals.get(aid)
    return apv is not None and apv["status"] == "APPROVED"


def is_expired(aid: str) -> bool:
    """Check if an approval has passed its TTL."""
    apv = _approvals.get(aid)
    if not apv or not apv.get("expires_at"):
        return False
    return datetime.now(timezone.utc).timestamp() > apv["expires_at"]


def get_pending_approvals() -> list[dict]:
    """Return all approvals currently in PENDING status (excluding expired)."""
    result = []
    for apv in _approvals.values():
        if apv["status"] != "PENDING":
            continue
        if is_expired(apv["id"]):
            _approvals[apv["id"]]["status"] = "EXPIRED"
            continue
        result.append(apv)
    _sync()
    return sorted(result, key=lambda x: x["created_at"])


def get_all_approvals(limit: int = 50) -> list[dict]:
    """Return all approval records, newest first."""
    all_apvs = sorted(
        _approvals.values(),
        key=lambda x: x["created_at"],
        reverse=True,
    )
    return list(all_apvs)[:limit]


def purge_old_approvals(keep_days: int = 7):
    """Remove resolved or expired approvals older than keep_days."""
    cutoff = datetime.now(timezone.utc).timestamp() - (keep_days * 86400)
    to_delete = []
    for aid, apv in _approvals.items():
        if apv["status"] in ("APPROVED", "REJECTED", "EXPIRED"):
            try:
                created = datetime.fromisoformat(apv["created_at"]).timestamp()
                if created < cutoff:
                    to_delete.append(aid)
            except Exception:
                pass
    for aid in to_delete:
        del _approvals[aid]
    if to_delete:
        _sync()
        log.info(f"Purged {len(to_delete)} old approvals.")


# =============================================================
# TELEGRAM APPROVAL REQUESTS
# =============================================================

def _telegram_post(payload: dict) -> bool:
    if not BOT_TOKEN or not CHAT_ID:
        log.warning("Telegram not configured — approval request not sent.")
        return False
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        return True
    except Exception as e:
        log.error(f"Telegram post failed: {e}")
        return False


def send_approval_request(aid: str) -> bool:
    """
    Send a Telegram message with Approve / Reject inline buttons
    for the given approval ID.
    """
    apv = _approvals.get(aid)
    if not apv:
        log.error(f"Cannot send approval request — ID not found: {aid}")
        return False

    label    = ACTION_TYPES.get(apv["action"], apv["action"])
    meta_str = json.dumps(apv.get("meta", {}), indent=2, default=str)[:300]
    ts       = apv["created_at"][:16]

    text = (
        f"🔐 <b>APPROVAL REQUIRED</b>\n"
        f"───────────────────────\n"
        f"ID:     <code>{aid}</code>\n"
        f"Action: {label}\n"
        f"Time:   {ts} UTC\n\n"
        f"<pre>{meta_str}</pre>\n\n"
        f"⚠️ This action will NOT execute until approved."
    )

    payload = {
        "chat_id":    CHAT_ID,
        "text":       text,
        "parse_mode": "HTML",
        "reply_markup": {
            "inline_keyboard": [[
                {"text": "✅ APPROVE", "callback_data": f"approve:{aid}"},
                {"text": "❌ REJECT",  "callback_data": f"reject:{aid}"},
            ]]
        },
    }

    return _telegram_post(payload)


def request_and_wait(
    action: str,
    meta: dict,
    description: str = "",
    poll_interval: int = 5,
    timeout: int = 300,
) -> str:
    """
    Synchronous blocking approval flow.

    Creates the approval, sends Telegram request, then polls
    until resolved or timed out.

    Returns: 'APPROVED', 'REJECTED', 'TIMEOUT', or 'ERROR'
    """
    import time

    try:
        aid = create_approval(action, meta, description)
        send_approval_request(aid)
        log.info(f"Waiting for approval: {aid}")

        elapsed = 0
        while elapsed < timeout:
            apv = _approvals.get(aid)
            if apv and apv["status"] != "PENDING":
                return apv["status"]
            if is_expired(aid):
                resolve_approval(aid, "REJECTED")
                return "TIMEOUT"
            time.sleep(poll_interval)
            elapsed += poll_interval

        resolve_approval(aid, "REJECTED")
        return "TIMEOUT"
    except Exception as e:
        log.error(f"request_and_wait error: {e}")
        return "ERROR"


# =============================================================
# SUMMARY REPORT
# =============================================================

def approval_summary() -> dict:
    """Return aggregate counts by status."""
    counts = {"PENDING": 0, "APPROVED": 0, "REJECTED": 0, "EXPIRED": 0}
    for apv in _approvals.values():
        status = apv.get("status", "UNKNOWN")
        counts[status] = counts.get(status, 0) + 1
    return {
        "total":    len(_approvals),
        "counts":   counts,
        "pending":  counts.get("PENDING", 0),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


# =============================================================
# CLI TEST
# =============================================================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("\n=== OMEGA APPROVAL GATE TEST ===\n")

    aid = create_approval(
        "TRANSFER",
        {"from": "WLT-001", "to": "WLT-002", "amount": 500.00},
        "Test transfer approval",
    )
    print(f"Created: {aid}")

    ok = send_approval_request(aid)
    print(f"Telegram sent: {ok}")

    pending = get_pending_approvals()
    print(f"Pending: {len(pending)}")

    resolve_approval(aid, "APPROVED")
    print(f"Approved: {is_approved(aid)}")

    summary = approval_summary()
    print(f"Summary: {summary}")
