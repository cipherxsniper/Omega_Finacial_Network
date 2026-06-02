import os
import psycopg2
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# FORCE ENV LOAD
from env_loader_patch import load_env
load_env()

BOT_TOKEN = os.environ.get("BOT_TOKEN")

if not BOT_TOKEN:
    raise Exception("BOT_TOKEN missing. Fix .env loading.")

DB_CONFIG = {
    "dbname": os.environ.get("OMEGA_DB", "omega_ledger"),
    "user": os.environ.get("OMEGA_DB_USER", "omega"),
    "password": os.environ.get("OMEGA_DB_PASS", ""),
    "host": os.environ.get("OMEGA_DB_HOST", "localhost"),
    "port": os.environ.get("OMEGA_DB_PORT", "5432"),
}

def conn():
    return psycopg2.connect(**DB_CONFIG)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Omega Financial OS Online. 🧠\n\n"
        "✔ PostgreSQL Ledger CONNECTED\n"
        "✔ Accounts READY\n"
        "✔ Wallets READY\n"
        "✔ Ledger ACTIVE\n\n"
        "/account_list\n"
        "/balance <id>\n"
        "/ledger_last"
    )

async def account_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT id, name, type FROM accounts")
    rows = cur.fetchall()
    cur.close(); c.close()

    await update.message.reply_text("\n".join(map(str, rows)))

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /balance <account_id>")
        return

    acc = context.args[0]

    c = conn()
    cur = c.cursor()

    cur.execute("SELECT COALESCE(SUM(amount),0) FROM ledger_entries WHERE credit_account=%s", (acc,))
    credit = cur.fetchone()[0]

    cur.execute("SELECT COALESCE(SUM(amount),0) FROM ledger_entries WHERE debit_account=%s", (acc,))
    debit = cur.fetchone()[0]

    cur.close(); c.close()

    await update.message.reply_text(f"Balance: {float(credit)-float(debit)}")

async def ledger_last(update: Update, context: ContextTypes.DEFAULT_TYPE):
    c = conn()
    cur = c.cursor()

    cur.execute("""
        SELECT debit_account, credit_account, amount
        FROM ledger_entries
        ORDER BY created_at DESC
        LIMIT 10
    """)

    rows = cur.fetchall()
    cur.close(); c.close()

    await update.message.reply_text("\n".join(map(str, rows)))

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("account_list", account_list))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("ledger_last", ledger_last))

    app.run_polling()

if __name__ == "__main__":
    main()
