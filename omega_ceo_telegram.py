#!/usr/bin/env python3
"""
=============================================================
OMEGA CEO TELEGRAM INTERFACE — Production Control Plane
=============================================================
Phone 1 component. Connects to PostgreSQL (omega_bank).
All reads only. No schema changes. Approval-gated writes.
=============================================================
"""

import os
import logging
import asyncio
import json
from datetime import datetime
from dotenv import load_dotenv

import psycopg2
from psycopg2.extras import RealDictCursor

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler("omega_ceo.log"),
        logging.StreamHandler(),
    ],
)

log = logging.getLogger("omega_ceo")

# =============================================================
# CONFIG
# =============================================================

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_CHAT_ID = int(os.getenv("TELEGRAM_CHAT_ID", "0"))

DB_CONFIG = {
    "dbname": os.getenv("OMEGA_DB_NAME", "omega_bank"),
    "user": os.getenv("OMEGA_DB_USER", "postgres"),
    "password": os.getenv("OMEGA_DB_PASS", ""),
    "host": os.getenv("OMEGA_DB_HOST", "127.0.0.1"),
    "port": os.getenv("OMEGA_DB_PORT", "5432"),
}

PENDING_APPROVALS: dict = {}
_approval_counter = 0

# =============================================================
# DATABASE LAYER
# =============================================================

def db_connect():
    return psycopg2.connect(**DB_CONFIG)


def get_accounts():
    try:
        conn = db_connect()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT *
            FROM accounts
            LIMIT 50
            ORDER BY created_at DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        log.error(e)
        return []


def get_balances():
    try:
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("""
            SELECT wallet_id,
                   SUM(CASE WHEN direction='CREDIT' THEN amount ELSE 0 END)
                 - SUM(CASE WHEN direction='DEBIT' THEN amount ELSE 0 END) AS balance
            FROM ledger_entries
            GROUP BY wallet_id
            ORDER BY balance DESC
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        log.error(e)
        return []


def get_ledger(limit=20):
    try:
        conn = db_connect()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT id, wallet_id, direction, amount, created_at
            FROM ledger_entries
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        log.error(e)
        return []


def get_system_snapshot():
    accounts = get_accounts()
    balances = get_balances()
    ledger = get_ledger(5)
    total_balance = sum(float(b[1] or 0) for b in balances)

    return {
        "accounts": accounts,
        "balances": balances,
        "ledger": ledger,
        "total_accounts": len(accounts),
        "total_wallets": len(balances),
        "total_balance": total_balance,
        "timestamp": datetime.utcnow().isoformat(),
    }


# =============================================================
# APPROVAL SYSTEM
# =============================================================

def create_approval(action, meta):
    global _approval_counter
    _approval_counter += 1
    aid = f"APV-{_approval_counter:04d}"

    PENDING_APPROVALS[aid] = {
        "id": aid,
        "action": action,
        "meta": meta,
        "status": "PENDING",
        "created_at": datetime.utcnow().isoformat(),
    }

    return aid


def resolve_approval(aid, decision):
    if aid not in PENDING_APPROVALS:
        return False

    PENDING_APPROVALS[aid]["status"] = decision
    return True


# =============================================================
# GUARD
# =============================================================

def is_admin(update: Update):
    return ADMIN_CHAT_ID == 0 or update.effective_chat.id == ADMIN_CHAT_ID


# =============================================================
# UI
# =============================================================

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    keyboard = [
        [InlineKeyboardButton("Accounts", callback_data="menu:accounts"),
         InlineKeyboardButton("Balances", callback_data="menu:balances")],
        [InlineKeyboardButton("Ledger", callback_data="menu:ledger"),
         InlineKeyboardButton("Snapshot", callback_data="menu:snapshot")],
        [InlineKeyboardButton("Approvals", callback_data="menu:approvals")]
    ]

    await update.message.reply_text(
        "OMEGA CEO DASHBOARD",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =============================================================
# CALLBACK ROUTER (SINGLE SOURCE ONLY)
# =============================================================

async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # SAFE GUARD: prevent duplicate callback execution
    if getattr(context, "_omega_lock", False):
        return
    context._omega_lock = True
    q = update.callback_query
    await q.answer()

    if not is_admin(update):
        return

    data = q.data

    if data == "menu:accounts":
        rows = get_accounts()
        msg = "\n".join([f"{r['id']} | {r['name']}" for r in rows])
        await q.edit_message_text(msg or "No accounts")
        return

    if data == "menu:balances":
        rows = get_balances()
        msg = "\n".join([f"{r[0]} : {r[1]}" for r in rows])
        await q.edit_message_text(msg or "No balances")
        return

    if data == "menu:ledger":
        rows = get_ledger()
        msg = "\n".join([f"{r['wallet_id']} {r['amount']}" for r in rows])
        await q.edit_message_text(msg or "No ledger")
        return

    if data == "menu:snapshot":
        snap = get_system_snapshot()
        await q.edit_message_text(json.dumps(snap, indent=2))
        return

    if data == "menu:approvals":
        pending = [v for v in PENDING_APPROVALS.values() if v["status"] == "PENDING"]
        await q.edit_message_text(json.dumps(pending, indent=2))
        return

    if data.startswith("approve:"):
        aid = data.split(":")[1]
        resolve_approval(aid, "APPROVED")
        await q.edit_message_text(f"APPROVED {aid}")
        return

    if data.startswith("reject:"):
        aid = data.split(":")[1]
        resolve_approval(aid, "REJECTED")
        await q.edit_message_text(f"REJECTED {aid}")
        return


# =============================================================
# MAIN (SINGLE EVENT LOOP SAFE)
# =============================================================

def main():
    if not BOT_TOKEN:
        log.error("Missing BOT_TOKEN")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CallbackQueryHandler(callback_router))

    log.info("OMEGA CEO BOT ONLINE")

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()

# =============================================================
# OMEGA SAFE EXPANSION LAYER (DO NOT MODIFY CORE LOGIC)
# =============================================================

import asyncio

# -------------------------------------------------------------
# SAFE ENTRYPOINT GUARD (prevents missing main / boot crashes)
# -------------------------------------------------------------
def _omega_safe_entry():
    try:
        main()
    except NameError as e:
        log.error(f"[OMEGA ENTRY ERROR] {e}")
        log.error("Missing symbol detected. Core handlers may not be fully loaded.")
    except RuntimeError as e:
        log.error(f"[OMEGA LOOP ERROR] {e}")
        log.error("Event loop conflict detected. Running fallback bootstrap.")
        try:
            loop = asyncio.get_event_loop()
            loop.create_task(main())
        except Exception as inner:
            log.error(f"[OMEGA FALLBACK FAILED] {inner}")

# -------------------------------------------------------------
# SAFE CALLBACK ROUTER WRAPPER (EXPANDS ONLY, DOES NOT REPLACE)
# -------------------------------------------------------------
