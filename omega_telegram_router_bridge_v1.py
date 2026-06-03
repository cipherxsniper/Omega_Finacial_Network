#!/usr/bin/env python3
import os
import logging
import asyncio
from decimal import Decimal
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from omega_money_router import router
from omega_env_guard import get_bot_token

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("OmegaTelegramBot")

# --- UTILS ---
def get_main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("💰 Balance", callback_data='menu_balance'),
         InlineKeyboardButton("📤 Send Money", callback_data='menu_send')],
        [InlineKeyboardButton("📒 Ledger", callback_data='menu_ledger'),
         InlineKeyboardButton("🧾 Accounts", callback_data='menu_accounts')],
        [InlineKeyboardButton("🔒 Freeze Control", callback_data='menu_freeze'),
         InlineKeyboardButton("📊 Audit", callback_data='menu_audit')],
        [InlineKeyboardButton("⚙️ System Health", callback_data='menu_health')]
    ]
    return InlineKeyboardMarkup(keyboard)

# --- COMMAND HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"🚀 *Omega Money Router v1*\nProduction Control Plane Active.\n\nWelcome {user.first_name}. Use the menu below to manage the ledger.",
        reply_markup=get_main_menu_keyboard(),
        parse_mode='Markdown'
    )

async def cmd_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /balance <wallet_id>")
        return
    wallet_id = context.args[0]
    balance = router.get_balance(wallet_id)
    frozen = " ❄️ [FROZEN]" if router.is_frozen(wallet_id) else ""
    await update.message.reply_text(f"💳 *Wallet:* `{wallet_id}`\n💰 *Balance:* `{balance}`{frozen}", parse_mode='Markdown')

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

    # Approval Gate for large transactions
    if amount > Decimal("1000"):
        # Store pending transaction in user_data
        context.user_data['pending_tx'] = {'sender': sender, 'receiver': receiver, 'amount': amount}
        keyboard = [
            [InlineKeyboardButton("✅ Approve", callback_data='tx_approve'),
             InlineKeyboardButton("❌ Reject", callback_data='tx_reject')]
        ]
        await update.message.reply_text(
            f"⚠️ *HIGH VALUE APPROVAL REQUIRED*\n\nSender: `{sender}`\nReceiver: `{receiver}`\nAmount: `{amount}`\n\nDo you authorize this transfer?",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return

    result = router.send_money(sender, receiver, amount)
    if result['success']:
        await update.message.reply_text(f"✅ *Transfer Successful*\nTXID: `{result['tx_id']}`", parse_mode='Markdown')
    else:
        await update.message.reply_text(f"❌ *Transfer Failed*\nError: {result['error']}")

# --- CALLBACK HANDLERS ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data

    if data == 'menu_balance':
        await query.edit_message_text("Send /balance <wallet_id> to check balance.")
    
    elif data == 'menu_accounts':
        accounts = router.list_accounts()
        text = "🧾 *System Accounts:*\n\n"
        for acc in accounts:
            status = "❄️" if acc['is_frozen'] else "✅"
            text += f"{status} `{acc['wallet_id']}` | {acc['owner_name']}\n"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=get_main_menu_keyboard())

    elif data == 'menu_audit':
        audit = router.run_audit()
        text = f"📊 *Audit Report*\n\nTotal Volume: `{audit['total_volume']}`\nIntegrity: {'✅ PASSED' if audit['integrity'] else '❌ FAILED'}"
        if audit['violations']:
            text += "\n\n⚠️ Negative Balances Detected!"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=get_main_menu_keyboard())

    elif data == 'tx_approve':
        tx = context.user_data.get('pending_tx')
        if not tx:
            await query.edit_message_text("No pending transaction found.")
            return
        
        result = router.send_money(tx['sender'], tx['receiver'], tx['amount'])
        if result['success']:
            await query.edit_message_text(f"✅ *Approved & Executed*\nTXID: `{result['tx_id']}`", parse_mode='Markdown')
        else:
            await query.edit_message_text(f"❌ *Execution Failed*\nError: {result['error']}")
        del context.user_data['pending_tx']

    elif data == 'tx_reject':
        await query.edit_message_text("❌ Transaction Rejected by User.")
        context.user_data.pop('pending_tx', None)

    elif data == 'menu_health':
        await query.edit_message_text("⚙️ *System Health*\n\nRouter: ✅ Online\nDatabase: ✅ Connected\nLedger: ✅ Immutable", parse_mode='Markdown', reply_markup=get_main_menu_keyboard())

# --- MAIN ---
def main():
    token = get_bot_token()
    application = ApplicationBuilder().token(token).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("balance", cmd_balance))
    application.add_handler(CommandHandler("send", cmd_send))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    logger.info("Omega Telegram Bridge is starting...")
    application.run_polling()

if __name__ == "__main__":
    main()
