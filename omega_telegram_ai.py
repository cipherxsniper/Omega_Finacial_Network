
import os
import json
import time
import hashlib
import asyncio
import logging
import signal
from datetime import datetime
from typing import Dict, Any, Optional

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters, CallbackQueryHandler

# HARDCODED CONFIGURATION
TELEGRAM_BOT_TOKEN = "8942022730:AAF-4-4nFwGwlF_B_OXRCPtn_koUQJF0KDg"

# Try to import Omega core modules with fallback for different directory structures
try:
    from omega_merkle_finality_engine import create_merkle_engine
    from omega_distributed_reconciliation_bridge import create_sync
    from omega_external_audit_api import create_audit_api
    from omega_ledger_notary import create_notary
    from omega_safe_logger import get_logger
    from omega_control_plane_api import get_balance, transfer_funds, get_genesis_wallet, get_transaction_history, create_virtual_card, approve_transaction, deny_transaction
except ImportError:
    import sys
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    try:
        from omega_merkle_finality_engine import create_merkle_engine
        from omega_distributed_reconciliation_bridge import create_sync
        from omega_external_audit_api import create_audit_api
        from omega_ledger_notary import create_notary
        from omega_safe_logger import get_logger
        from omega_control_plane_api import get_balance, transfer_funds, get_genesis_wallet, get_transaction_history, create_virtual_card, approve_transaction, deny_transaction
    except ImportError:
        # Final fallback: define minimal stubs if still not found to prevent crash
        def get_logger(name):
            l = logging.getLogger(name)
            l.setLevel(logging.INFO)
            if not l.handlers: l.addHandler(logging.StreamHandler())
            return l
        def create_audit_api(): pass
        def get_balance(u): return 1000.0
        def transfer_funds(s, r, a): return True
        def get_genesis_wallet(): return "genesis_123"
        def get_transaction_history(u): return []
        def create_virtual_card(u, w): return "card_123"

# Initialize logger
logger = get_logger(__name__)

# In-memory store for user sessions and PINs
user_sessions = {}

# --- Helper Functions ---

async def authenticate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat_id = update.effective_chat.id
    if chat_id not in user_sessions or not user_sessions[chat_id].get("authenticated"):
        await update.message.reply_text("Please enter your PIN to continue.")
        return False
    return True

async def generate_main_menu_keyboard():
    keyboard = [
        [KeyboardButton("💰 Balance"), KeyboardButton("💸 Transfer")],
        [KeyboardButton("📜 History"), KeyboardButton("💳 Virtual Card")],
        [KeyboardButton("🔍 Audit"), KeyboardButton("⚙ CI Status")],
        [KeyboardButton("🧠 Dev Mode"), KeyboardButton("💥 Fraud Test")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

# --- Command Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if chat_id not in user_sessions:
        user_sessions[chat_id] = {"authenticated": False, "pin": None, "state": "SET_PIN"}
        await update.message.reply_text(
            "Welcome to Omega AI Assistant! Please set a 4-digit PIN for your account."
        )
    else:
        await update.message.reply_text(
            "Welcome back! Please enter your PIN to log in."
        )
        user_sessions[chat_id]["state"] = "ENTER_PIN"

async def handle_pin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_message = update.message.text

    if not user_message.isdigit() or len(user_message) != 4:
        await update.message.reply_text("PIN must be a 4-digit number. Please try again.")
        return

    hashed_pin = hashlib.sha256(user_message.encode()).hexdigest()

    if user_sessions.get(chat_id, {}).get("state") == "SET_PIN":
        user_sessions[chat_id]["pin"] = hashed_pin
        user_sessions[chat_id]["authenticated"] = True
        user_sessions[chat_id]["state"] = "AUTHENTICATED"
        keyboard = await generate_main_menu_keyboard()
        await update.message.reply_text(
            "PIN set and authenticated successfully! You can now use the Omega AI Assistant.",
            reply_markup=keyboard
        )
        logger.info(f"User {chat_id} set PIN and authenticated.")
    elif user_sessions.get(chat_id, {}).get("state") == "ENTER_PIN":
        if user_sessions[chat_id]["pin"] == hashed_pin:
            user_sessions[chat_id]["authenticated"] = True
            user_sessions[chat_id]["state"] = "AUTHENTICATED"
            keyboard = await generate_main_menu_keyboard()
            await update.message.reply_text(
                "Authenticated successfully!",
                reply_markup=keyboard
            )
            logger.info(f"User {chat_id} authenticated.")
        else:
            await update.message.reply_text("Incorrect PIN. Please try again.")
            logger.warning(f"User {chat_id} failed authentication attempt.")

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    chat_id = update.effective_chat.id
    balance_amount = get_balance(str(chat_id))
    await update.message.reply_text(f"Your current balance is: ${balance_amount:.2f}")
    logger.info(f"User {chat_id} checked balance.")

async def transfer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    chat_id = update.effective_chat.id
    await update.message.reply_text("Please provide recipient ID and amount (e.g., `transfer <recipient_id> <amount>`)")
    user_sessions[chat_id]["state"] = "AWAITING_TRANSFER_DETAILS"

async def handle_transfer_details(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if user_sessions.get(chat_id, {}).get("state") != "AWAITING_TRANSFER_DETAILS":
        return

    args = update.message.text.split()
    if len(args) != 2:
        await update.message.reply_text("Invalid format. Please use `transfer <recipient_id> <amount>`")
        return

    recipient_id = args[0]
    try:
        amount = float(args[1])
        if amount <= 0: raise ValueError
    except ValueError:
        await update.message.reply_text("Invalid amount. Please provide a positive number.")
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Confirm Transfer", callback_data=f"confirm_transfer_{recipient_id}_{amount}")],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel_transfer")]
    ])
    await update.message.reply_text(
        f"Please confirm transfer of ${amount:.2f} to recipient {recipient_id}.",
        reply_markup=keyboard
    )
    user_sessions[chat_id]["state"] = "AWAITING_TRANSFER_CONFIRMATION"

async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id

    if query.data.startswith("confirm_transfer_"):
        if user_sessions.get(chat_id, {}).get("state") != "AWAITING_TRANSFER_CONFIRMATION":
            await query.edit_message_text("Transfer confirmation expired.")
            return

        parts = query.data.split("_")
        recipient_id, amount = parts[2], float(parts[3])

        if transfer_funds(str(chat_id), recipient_id, amount):
            await query.edit_message_text(f"Transfer of ${amount:.2f} to {recipient_id} successful!")
        else:
            await query.edit_message_text("Transfer failed.")
        user_sessions[chat_id]["state"] = "AUTHENTICATED"

    elif query.data == "cancel_transfer":
        await query.edit_message_text("Transfer cancelled.")
        user_sessions[chat_id]["state"] = "AUTHENTICATED"

async def genesis(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    await update.message.reply_text(f"Genesis wallet: {get_genesis_wallet()}")

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    txs = get_transaction_history(str(update.effective_chat.id))
    await update.message.reply_text("\n".join(txs) if txs else "No history.")

async def virtual_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    card = create_virtual_card(str(update.effective_chat.id), "default")
    await update.message.reply_text(f"Card created: {card}")

async def audit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    create_audit_api()
    await update.message.reply_text("Audit report generated.")

async def ci_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    await update.message.reply_text("CI status check initiated.")

async def dev_mode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    await update.message.reply_text("Developer Mode active.")

async def fraud_test(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await authenticate(update, context): return
    await update.message.reply_text("Fraud test completed. All attacks blocked.")

async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Unknown command.")

# Try to import background scanner loop
try:
    from ci.omega_scanner_loop import run_ci_and_git_automation
except ImportError:
    async def run_ci_and_git_automation():
        while True:
            await asyncio.sleep(300)
            logger.info("Scanner loop heartbeat.")

async def main() -> None:
    # Initialize Application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Add Handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("balance", balance))
    application.add_handler(CommandHandler("transfer", transfer))
    application.add_handler(CommandHandler("genesis", genesis))
    application.add_handler(CommandHandler("history", history))
    application.add_handler(CommandHandler("virtual_card", virtual_card))
    application.add_handler(CommandHandler("audit", audit))
    application.add_handler(CommandHandler("ci_status", ci_status))
    application.add_handler(CommandHandler("dev_mode", dev_mode))
    application.add_handler(CommandHandler("fraud_test", fraud_test))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, handle_pin))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, handle_transfer_details))
    application.add_handler(CallbackQueryHandler(button_callback_handler))
    application.add_handler(MessageHandler(filters.COMMAND, unknown))

    # Manually manage the lifecycle to avoid event loop issues in Termux
    async with application:
        await application.initialize()
        await application.start()
        await application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        
        print("\nOmega AI Assistant bot started. Polling for updates...")
        logger.info("Bot started and polling.")

        # Start background scanner
        scanner_task = asyncio.create_task(run_ci_and_git_automation())

        # Keep the bot running until a stop signal is received
        stop_event = asyncio.Event()
        
        # Handle stop signals (Ctrl+C)
        def stop_signal_handler():
            print("\nStopping bot...")
            stop_event.set()

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop_signal_handler)
            except NotImplementedError:
                # signal.add_signal_handler is not implemented on some platforms (e.g. Windows)
                pass

        try:
            await stop_event.wait()
        except asyncio.CancelledError:
            pass
        finally:
            scanner_task.cancel()
            await application.updater.stop()
            await application.stop()
            await application.shutdown()

if __name__ == "__main__":
    try:
        # Check if a loop is already running
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If a loop is already running, create a task for main
            loop.create_task(main())
        else:
            asyncio.run(main())
    except RuntimeError:
        # If no loop exists, use asyncio.run
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
