#!/usr/bin/env python3
import os
import logging
import asyncio
from decimal import Decimal
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes
from omega_unified_bank_router import router

# --- CONFIG ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    print("CRITICAL ERROR: TELEGRAM_BOT_TOKEN is missing.")
    exit(1)

# --- LOGGING ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("OmegaControlPlane")

# --- UI HELPERS ---
def main_menu():
    keyboard = [
        [InlineKeyboardButton("💰 Balance", callback_data='btn_balance'),
         InlineKeyboardButton("📤 Send Money", callback_data='btn_send')],
        [InlineKeyboardButton("📒 Ledger", callback_data='btn_ledger'),
         InlineKeyboardButton("🧾 Accounts", callback_data='btn_accounts')],
        [InlineKeyboardButton("🏦 Bank Snapshot", callback_data='btn_snapshot')],
        [InlineKeyboardButton("📊 Audit", callback_data='btn_audit'),
         InlineKeyboardButton("🔒 Freeze Control", callback_data='btn_freeze')]
    ]
    return InlineKeyboardMarkup(keyboard)

# --- HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚀 *Omega Production Control Plane*\nUnified Financial Interface Active.",
        reply_markup=main_menu(),
        parse_mode='Markdown'
    )

async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == 'btn_accounts':
        accounts = router.get_accounts()
        text = "🧾 *System Accounts:*\n\n"
        for acc in accounts:
            status = "❄️" if acc['is_frozen'] else "✅"
            text += f"{status} `{acc['wallet_id']}` | {acc['owner_name']}\n"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=main_menu())

    elif query.data == 'btn_snapshot':
        snap = router.get_bank_snapshot()
        text = f"🏦 *Bank Snapshot* ({snap['timestamp']})\n\n"
        for acc in snap['accounts']:
            status = "❄️" if acc['frozen'] else "✅"
            text += f"{status} `{acc['wallet_id']}`: ${acc['balance']:.2f}\n"
        text += f"\n*System Total:* `${snap['system_total']:.2f}`"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=main_menu())

    elif query.data == 'btn_audit':
        audit = router.run_audit()
        text = f"📊 *System Audit*\n\nTotal Volume: `${audit['total_volume']:.2f}`\nStatus: `{audit['status']}`"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=main_menu())

    elif query.data == 'tx_approve':
        tx = context.user_data.get('pending_tx')
        if not tx:
            await query.edit_message_text("No pending transaction found.")
            return
        result = router.send_money(tx['sender'], tx['receiver'], tx['amount'])
        if result['success']:
            await query.edit_message_text(f"✅ *Approved & Executed*\nTXID: `{result['tx_id']}`", parse_mode='Markdown')
        else:
            await query.edit_message_text(f"❌ *Failed:* {result['error']}")
        context.user_data.pop('pending_tx', None)

    elif query.data == 'tx_reject':
        await query.edit_message_text("❌ Transaction Rejected.")
        context.user_data.pop('pending_tx', None)

    else:
        await query.edit_message_text(f"Command `{query.data}` is active. Please use the corresponding /command.", parse_mode='Markdown', reply_markup=main_menu())

async def cmd_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /balance <wallet_id>")
        return
    wallet_id = context.args[0]
    balance = router.get_balance(wallet_id)
    await update.message.reply_text(f"💰 *Balance for* `{wallet_id}`: `${balance:.2f}`", parse_mode='Markdown')

async def cmd_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 3:
        await update.message.reply_text("Usage: /send <from> <to> <amount>")
        return
    sender, receiver, amount_str = context.args[0], context.args[1], context.args[2]
    try:
        amount = Decimal(amount_str)
    except:
        await update.message.reply_text("Invalid amount.")
        return

    # Approval Gate > 1000
    if amount > Decimal("1000"):
        context.user_data['pending_tx'] = {'sender': sender, 'receiver': receiver, 'amount': amount}
        keyboard = [[InlineKeyboardButton("✅ Approve", callback_data='tx_approve'),
                     InlineKeyboardButton("❌ Reject", callback_data='tx_reject')]]
        await update.message.reply_text(
            f"⚠️ *HIGH VALUE APPROVAL*\n\nFrom: `{sender}`\nTo: `{receiver}`\nAmount: `${amount}`\n\nAuthorize?",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return

    result = router.send_money(sender, receiver, amount)
    if result['success']:
        await update.message.reply_text(f"✅ *Success*\nTXID: `{result['tx_id']}`", parse_mode='Markdown')
    else:
        await update.message.reply_text(f"❌ *Error:* {result['error']}")

# --- MAIN ---
def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("balance", cmd_balance))
    app.add_handler(CommandHandler("send", cmd_send))
    app.add_handler(CallbackQueryHandler(handle_buttons))
    
    logger.info("Omega Telegram Control Plane is starting...")
    app.run_polling()

if __name__ == "__main__":
    main()
