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
import fix_paths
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

# In-memory pending approvals: {approval_id: {action, meta, status}}
PENDING_APPROVALS: dict = {}
_approval_counter = 0


# =============================================================
# DATABASE LAYER (READ-ONLY, NO SCHEMA CHANGES)
# =============================================================

def db_connect():
    return psycopg2.connect(**DB_CONFIG)


def get_accounts() -> list:
    try:
        conn = db_connect()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT id, name, type, created_at
            FROM accounts
            ORDER BY created_at DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        log.error(f"get_accounts error: {e}")
        return []


def get_balances() -> list:
    try:
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("""
            SELECT
                wallet_id,
                SUM(CASE WHEN direction = 'CREDIT' THEN amount ELSE 0 END)
              - SUM(CASE WHEN direction = 'DEBIT'  THEN amount ELSE 0 END) AS balance
            FROM ledger_entries
            GROUP BY wallet_id
            ORDER BY balance DESC
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        log.error(f"get_balances error: {e}")
        return []


def get_ledger(limit: int = 20) -> list:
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
        log.error(f"get_ledger error: {e}")
        return []


def get_system_snapshot() -> dict:
    accounts = get_accounts()
    balances = get_balances()
    ledger = get_ledger(5)
    total_balance = sum(float(b[1] or 0) for b in balances)
    return {
        "accounts": accounts,
        "balances": balances,
        "ledger": ledger,
        "total_wallets": len(balances),
        "total_accounts": len(accounts),
        "total_balance": total_balance,
        "timestamp": datetime.utcnow().isoformat(),
    }


def get_filesystem_snapshot() -> list:
    """Scan Omega directories and return file tree."""
    watch_paths_raw = os.getenv("WATCH_PATHS", os.path.expanduser("~/Omega-Production"))
    watch_paths = [p.strip() for p in watch_paths_raw.split(",")]
    results = []
    for root_path in watch_paths:
        if not os.path.exists(root_path):
            results.append({"path": root_path, "exists": False, "files": []})
            continue
        files = []
        for dirpath, dirnames, filenames in os.walk(root_path):
            dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", "node_modules"}]
            for fname in filenames:
                if fname.endswith(".pyc"):
                    continue
                fpath = os.path.join(dirpath, fname)
                try:
                    stat = os.stat(fpath)
                    files.append({
                        "file": os.path.relpath(fpath, root_path),
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%m-%d %H:%M"),
                    })
                except Exception:
                    pass
        results.append({"path": root_path, "exists": True, "files": files[:30]})
    return results


# =============================================================
# APPROVAL SYSTEM
# =============================================================

def create_approval(action: str, meta: dict) -> str:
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
    log.info(f"Approval created: {aid} | {action}")
    return aid


def resolve_approval(aid: str, decision: str) -> bool:
    if aid not in PENDING_APPROVALS:
        return False
    PENDING_APPROVALS[aid]["status"] = decision
    PENDING_APPROVALS[aid]["resolved_at"] = datetime.utcnow().isoformat()
    log.info(f"Approval {aid} → {decision}")
    return True


# =============================================================
# GUARD: admin only
# =============================================================

def is_admin(update: Update) -> bool:
    uid = update.effective_chat.id
    if ADMIN_CHAT_ID and uid != ADMIN_CHAT_ID:
        log.warning(f"Unauthorized access attempt from chat_id={uid}")
        return False
    return True


# =============================================================
# MAIN DASHBOARD
# =============================================================

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    keyboard = [
        [InlineKeyboardButton("🏦 Accounts",  callback_data="menu:accounts"),
         InlineKeyboardButton("💰 Balances",  callback_data="menu:balances")],
        [InlineKeyboardButton("📒 Ledger",    callback_data="menu:ledger"),
         InlineKeyboardButton("📁 Files",     callback_data="menu:files")],
        [InlineKeyboardButton("🔄 Transfers", callback_data="menu:transfer"),
         InlineKeyboardButton("✅ Approvals", callback_data="menu:approvals")],
        [InlineKeyboardButton("🧠 Snapshot",  callback_data="menu:snapshot")],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    msg = (
        "╔══════════════════════════════╗\n"
        "║  🏛  OMEGA CEO DASHBOARD      ║\n"
        "╚══════════════════════════════╝\n\n"
        f"🟢 System Online\n"
        f"🕐 {ts}\n\n"
        "Select an operation:"
    )
    await update.message.reply_text(msg, reply_markup=markup)


# =============================================================
# CALLBACK ROUTER
# =============================================================

async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not is_admin(update):
        return

    data = query.data

    if data == "menu:accounts":
        await _show_accounts(query)
    elif data == "menu:balances":
        await _show_balances(query)
    elif data == "menu:ledger":
        await _show_ledger(query)
    elif data == "menu:files":
        await _show_files(query)
    elif data == "menu:snapshot":
        await _show_snapshot(query)
    elif data == "menu:transfer":
        await _show_transfer_prompt(query)
    elif data == "menu:approvals":
        await _show_approvals(query)
    elif data.startswith("approve:"):
        aid = data.split(":", 1)[1]
        resolve_approval(aid, "APPROVED")
        await query.edit_message_text(f"✅ Approved: {aid}")
    elif data.startswith("reject:"):
        aid = data.split(":", 1)[1]
        resolve_approval(aid, "REJECTED")
        await query.edit_message_text(f"❌ Rejected: {aid}")
    else:
        await query.edit_message_text("⚠️ Unknown action.")


# =============================================================
# VIEW HANDLERS
# =============================================================

async def _show_accounts(query):
    rows = get_accounts()
    if not rows:
        await query.edit_message_text("⚠️ No accounts found or DB unavailable.")
        return
    msg = "🏦 ACCOUNTS\n" + "─" * 32 + "\n"
    for r in rows[:20]:
        ts = str(r.get("created_at", ""))[:10]
        msg += f"• {r.get('id','')} | {r.get('name','NULL')} | {r.get('type','NULL')} | {ts}\n"
    keyboard = [[InlineKeyboardButton("« Back", callback_data="menu:start")]]
    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


async def _show_balances(query):
    rows = get_balances()
    if not rows:
        await query.edit_message_text("⚠️ No balance data or DB unavailable.")
        return
    msg = "💰 BALANCES (OMEGA BANK)\n" + "─" * 32 + "\n"
    total = 0.0
    for r in rows[:20]:
        bal = float(r[1] or 0)
        total += bal
        msg += f"• {r[0]} : {bal:,.2f}\n"
    msg += "─" * 32 + f"\n💎 TOTAL: {total:,.2f}"
    keyboard = [[InlineKeyboardButton("« Back", callback_data="menu:start")]]
    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


async def _show_ledger(query):
    rows = get_ledger(15)
    if not rows:
        await query.edit_message_text("⚠️ No ledger entries or DB unavailable.")
        return
    msg = "📒 LEDGER (LATEST 15)\n" + "─" * 32 + "\n"
    for r in rows:
        ts = str(r.get("created_at", ""))[:16]
        direction = "▲" if r.get("direction") == "CREDIT" else "▼"
        msg += f"{direction} {r.get('amount',0):>10} | {r.get('wallet_id','')} | {ts}\n"
    keyboard = [[InlineKeyboardButton("« Back", callback_data="menu:start")]]
    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


async def _show_files(query):
    snapshots = get_filesystem_snapshot()
    msg = "📁 FILESYSTEM SNAPSHOT\n" + "─" * 32 + "\n"
    for snap in snapshots:
        path = snap["path"]
        if not snap["exists"]:
            msg += f"\n⚠️ {path}\n   (not found)\n"
            continue
        files = snap["files"]
        msg += f"\n📂 {path}\n"
        for f in files[:15]:
            msg += f"  • {f['file']} ({f['size']}b) {f['modified']}\n"
        if len(files) > 15:
            msg += f"  ... +{len(files)-15} more\n"
    keyboard = [[InlineKeyboardButton("« Back", callback_data="menu:start")]]
    await query.edit_message_text(msg[:4000], reply_markup=InlineKeyboardMarkup(keyboard))


async def _show_snapshot(query):
    snap = get_system_snapshot()
    msg = (
        "🧠 OMEGA SYSTEM SNAPSHOT\n"
        "─" * 32 + "\n"
        f"📊 Accounts      : {snap['total_accounts']}\n"
        f"💼 Wallets       : {snap['total_wallets']}\n"
        f"💎 Total Balance : {snap['total_balance']:,.2f}\n"
        f"📒 Ledger (last5): {len(snap['ledger'])} entries\n"
        f"🕐 As of         : {snap['timestamp'][:16]} UTC\n"
    )
    keyboard = [[InlineKeyboardButton("« Back", callback_data="menu:start")]]
    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


async def _show_transfer_prompt(query):
    msg = (
        "🔄 TRANSFER INITIATION\n"
        "─" * 32 + "\n"
        "Use command:\n\n"
        "/transfer <from_wallet> <to_wallet> <amount>\n\n"
        "Example:\n"
        "/transfer WLT-001 WLT-002 500.00\n\n"
        "⚠️ All transfers require approval before execution."
    )
    keyboard = [[InlineKeyboardButton("« Back", callback_data="menu:start")]]
    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


async def _show_approvals(query):
    pending = [v for v in PENDING_APPROVALS.values() if v["status"] == "PENDING"]
    if not pending:
        await query.edit_message_text(
            "✅ No pending approvals.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="menu:start")]])
        )
        return
    buttons = []
    msg = "✅ PENDING APPROVALS\n" + "─" * 32 + "\n"
    for apv in pending[:10]:
        aid = apv["id"]
        msg += f"\n[{aid}] {apv['action']}\n"
        meta_str = json.dumps(apv.get("meta", {}), default=str)[:80]
        msg += f"  {meta_str}\n"
        buttons.append([
            InlineKeyboardButton(f"✅ Approve {aid}", callback_data=f"approve:{aid}"),
            InlineKeyboardButton(f"❌ Reject {aid}",  callback_data=f"reject:{aid}"),
        ])
    buttons.append([InlineKeyboardButton("« Back", callback_data="menu:start")])
    await query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(buttons))


# =============================================================
# COMMAND HANDLERS
# =============================================================

async def cmd_accounts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    rows = get_accounts()
    msg = "🏦 ACCOUNTS\n" + "─" * 28 + "\n"
    for r in rows[:25]:
        msg += f"• {r.get('id','')} | {r.get('name','?')} | {r.get('type','?')}\n"
    await update.message.reply_text(msg or "No accounts found.")


async def cmd_balances(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    rows = get_balances()
    msg = "💰 BALANCES\n" + "─" * 28 + "\n"
    total = 0.0
    for r in rows:
        bal = float(r[1] or 0)
        total += bal
        msg += f"• {r[0]} : {bal:,.2f}\n"
    msg += f"\n💎 TOTAL: {total:,.2f}"
    await update.message.reply_text(msg or "No balance data.")


async def cmd_ledger(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    rows = get_ledger(20)
    msg = "📒 LEDGER\n" + "─" * 28 + "\n"
    for r in rows:
        ts = str(r.get("created_at", ""))[:16]
        d = "▲" if r.get("direction") == "CREDIT" else "▼"
        msg += f"{d} {r.get('amount'):>10} | {r.get('wallet_id','')} | {ts}\n"
    await update.message.reply_text(msg or "No ledger entries.")


async def cmd_snapshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    snap = get_system_snapshot()
    msg = (
        "🧠 OMEGA SNAPSHOT\n"
        f"Accounts: {snap['total_accounts']}\n"
        f"Wallets: {snap['total_wallets']}\n"
        f"Total Balance: {snap['total_balance']:,.2f}\n"
        f"Time: {snap['timestamp'][:16]} UTC"
    )
    await update.message.reply_text(msg)


async def cmd_transfer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    args = context.args
    if len(args) != 3:
        await update.message.reply_text(
            "Usage: /transfer <from_wallet> <to_wallet> <amount>\n"
            "Example: /transfer WLT-001 WLT-002 500.00"
        )
        return
    from_w, to_w, amount_str = args
    try:
        amount = float(amount_str)
    except ValueError:
        await update.message.reply_text("⚠️ Invalid amount.")
        return

    meta = {"from": from_w, "to": to_w, "amount": amount}
    aid = create_approval("TRANSFER", meta)

    keyboard = [
        [
            InlineKeyboardButton("✅ Approve", callback_data=f"approve:{aid}"),
            InlineKeyboardButton("❌ Reject",  callback_data=f"reject:{aid}"),
        ]
    ]
    msg = (
        f"🔄 TRANSFER REQUEST\n"
        f"ID: {aid}\n"
        f"From: {from_w}\n"
        f"To:   {to_w}\n"
        f"Amt:  {amount:,.2f}\n\n"
        f"⚠️ Approve to execute."
    )
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


async def cmd_approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /approve <id>")
        return
    aid = args[0].upper()
    ok = resolve_approval(aid, "APPROVED")
    await update.message.reply_text(f"✅ {aid} approved." if ok else f"⚠️ {aid} not found.")


async def cmd_reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /reject <id>")
        return
    aid = args[0].upper()
    ok = resolve_approval(aid, "REJECTED")
    await update.message.reply_text(f"❌ {aid} rejected." if ok else f"⚠️ {aid} not found.")


async def cmd_approvals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    pending = [v for v in PENDING_APPROVALS.values() if v["status"] == "PENDING"]
    if not pending:
        await update.message.reply_text("✅ No pending approvals.")
        return
    msg = "✅ PENDING APPROVALS\n" + "─" * 28 + "\n"
    for apv in pending:
        msg += f"[{apv['id']}] {apv['action']} | {json.dumps(apv.get('meta',{}), default=str)[:60]}\n"
    await update.message.reply_text(msg)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    pending_count = sum(1 for v in PENDING_APPROVALS.values() if v["status"] == "PENDING")
    msg = (
        "🟢 OMEGA STATUS\n"
        f"DB Host: {DB_CONFIG['host']}:{DB_CONFIG['port']}\n"
        f"DB Name: {DB_CONFIG['dbname']}\n"
        f"Pending Approvals: {pending_count}\n"
        f"Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    )
    await update.message.reply_text(msg)


# =============================================================
# BACK BUTTON HANDLER (re-show dashboard)
# =============================================================

async def _back_to_start(query):
    keyboard = [
        [InlineKeyboardButton("🏦 Accounts",  callback_data="menu:accounts"),
         InlineKeyboardButton("💰 Balances",  callback_data="menu:balances")],
        [InlineKeyboardButton("📒 Ledger",    callback_data="menu:ledger"),
         InlineKeyboardButton("📁 Files",     callback_data="menu:files")],
        [InlineKeyboardButton("🔄 Transfers", callback_data="menu:transfer"),
         InlineKeyboardButton("✅ Approvals", callback_data="menu:approvals")],
        [InlineKeyboardButton("🧠 Snapshot",  callback_data="menu:snapshot")],
    ]
    await query.edit_message_text(
        "╔══════════════════════════════╗\n"
        "║  🏛  OMEGA CEO DASHBOARD      ║\n"
        "╚══════════════════════════════╝\n\n"
        "Select an operation:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# Override callback_router to handle back button
_orig_router = callback_router

# =============================================================
# OMEGA BOOTSTRAP PATCH (SAFE RUNTIME LAYER)
# =============================================================

import os
from pathlib import Path

def omega_bootstrap():
    """
    Ensures environment + runtime visibility are consistent.
    Prevents silent startup failure.
    """

    env_path = Path("~/Omega-Production/omega_bank/.env").expanduser()

    if env_path.exists():
        from dotenv import load_dotenv
        load_dotenv(env_path)
        print(f"[OMEGA] Loaded env: {env_path}")
    else:
        print(f"[OMEGA] WARNING: .env not found at {env_path}")

    token = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN")

    print(f"[OMEGA] Telegram token loaded: {bool(token)}")

    return token


# =============================================================
# OMEGA STARTUP DEBUG (VISIBLE BOOT TRACE)
# =============================================================

print("=================================================")
print("OMEGA CEO BOT STARTING")
print("DB:", os.getenv("OMEGA_DB", "omega_bank"))
print("HOST:", os.getenv("OMEGA_DB_HOST", "localhost"))
print("WATCH MODE: READY")
print("=================================================")


# =============================================================
# OMEGA REVENUE LOOP HOOK (PHONE 2 → TELEGRAM)
# =============================================================

async def push_lead_to_telegram(app, lead: dict):
    """
    Called by Phone 2 watcher or scraper pipeline.
    Sends live lead alerts to CEO dashboard.
    """

    try:
        msg = (
            "🚨 NEW LEAD DISCOVERED\n"
            "──────────────────────\n"
            f"🏢 {lead.get('business_name')}\n"
            f"🌐 {lead.get('website')}\n"
            f"🏷️ {lead.get('industry')}\n"
            f"📊 Score: {lead.get('score')}\n"
            f"🎯 Intent: {lead.get('intent')}\n"
        )

        await app.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=msg
        )

    except Exception as e:
        print(f"[OMEGA] Lead push failed: {e}")


# =============================================================
# FAIL-FAST SAFETY (NO SILENT EXIT)
# =============================================================

BOT_TOKEN = omega_bootstrap()

if not BOT_TOKEN:
    raise RuntimeError("OMEGA CRITICAL: Telegram token missing")


# FORCE ENTRYPOINT (OMEGA PATCH)
if __name__ == "__main__":
    main()


# =============================================================
# OMEGA MAIN RECOVERY PATCH
# =============================================================

def main():
    print("[OMEGA] main() recovered - bot should be wired here")

    if not BOT_TOKEN:
        print("[OMEGA] ERROR: BOT_TOKEN missing")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("accounts", cmd_accounts))
    app.add_handler(CommandHandler("balances", cmd_balances))
    app.add_handler(CommandHandler("ledger", cmd_ledger))
    app.add_handler(CommandHandler("snapshot", cmd_snapshot))
    app.add_handler(CommandHandler("transfer", cmd_transfer))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("reject", cmd_reject))
    app.add_handler(CommandHandler("approvals", cmd_approvals))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CallbackQueryHandler(callback_router))

    print("[OMEGA] starting polling...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()

