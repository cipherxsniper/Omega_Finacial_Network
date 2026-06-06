import os
import hashlib
import asyncio
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from omega_telegram_commands import balance, transfer, history, card

# -------------------------
# SESSION STATE
# -------------------------
user_sessions = {}

# -------------------------
# AUTH
# -------------------------
async def authenticate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in user_sessions or not user_sessions[chat_id].get("auth"):
        await update.message.reply_text("Send PIN")
        return False
    return True

# -------------------------
# KEYBOARD
# -------------------------
def menu():
    return ReplyKeyboardMarkup([
        [KeyboardButton("💰 Balance"), KeyboardButton("💸 Transfer")],
        [KeyboardButton("📜 History"), KeyboardButton("💳 Card")]
    ], resize_keyboard=True)

# -------------------------
# COMMANDS
# -------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_sessions[chat_id] = {"auth": True}
    await update.message.reply_text("Omega Treasury Online", reply_markup=menu())

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from omega_control_plane_api import get_balance
    result = get_balance()
    await update.message.reply_text(f"💰 {result["formatted"]}")

async def transfer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("TRANSFER MODE")

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("[]")

async def card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from omega_treasury_card_engine import issue_treasury_card
    await update.message.reply_text(str(issue_treasury_card("TREASURY")))

async def router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "💰 Balance":
        return await balance(update, context)

    if text == "💸 Transfer":
        return await transfer(update, context)

    if text == "📜 History":
        return await history(update, context)

    if text == "💳 Card":
        return await card(update, context)

# -------------------------
# MAIN
# -------------------------
def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, router))

    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("transfer", transfer))
    app.add_handler(CommandHandler("history", history))
    app.add_handler(CommandHandler("card", card))


    print("OMEGA BOT ONLINE")
    app.run_polling()

if __name__ == "__main__":
    main()
