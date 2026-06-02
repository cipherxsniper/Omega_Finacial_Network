import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ai_brain import build_context

load_dotenv(".env_1")

BOT_TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = """Omega Financial Network:
Omega Financial OS Online 🧠

Status:
✔ AI Brain: ACTIVE
✔ Filesystem: LINKED
✔ Telegram OS: ONLINE

Commands:
/scan → full system dump
/context → AI sees entire project
"""
    await update.message.reply_text(msg)

async def scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = build_context()
    await update.message.reply_text(data[:4000])

async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("scan", scan))

    print("[OMEGA] Telegram OS ONLINE")
    app.run_polling()

if __name__ == "__main__":
    main()
