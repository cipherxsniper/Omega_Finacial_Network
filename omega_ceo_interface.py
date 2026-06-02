
from telegram import Update
from telegram.ext import ContextTypes

from omega_bridge import (
    get_accounts,
    get_balances,
    ledger_last,
    raw_tables,
    scan_cd
)

# ----------------------------
# FORMATTERS
# ----------------------------

def fmt_accounts(rows):
    msg = "🏦 ACCOUNTS\n\n"
    for r in rows:
        msg += f"{r[0]} | {r[1]} | {r[2]}\n"
    return msg


def fmt_balances(rows):
    msg = "💰 BALANCES\n\n"
    for r in rows:
        msg += f"{r[0]} : {r[1]}\n"
    return msg


def fmt_ledger(rows):
    msg = "📒 LEDGER (LAST)\n\n"
    for r in rows:
        msg += f"{r}\n"
    return msg


def fmt_files(rows):
    msg = "📁 OMEGA FILESYSTEM\n\n"
    for path, size in rows[:50]:
        msg += f"{size} bytes | {path}\n"
    return msg


# ----------------------------
# CEO COMMANDS
# ----------------------------

async def account_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = get_accounts()
    await update.message.reply_text(fmt_accounts(rows))


async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = get_balances()
    await update.message.reply_text(fmt_balances(rows))


async def ledger_last(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = ledger_last(20)
    await update.message.reply_text(fmt_ledger(rows))


async def scan_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = scan_cd()
    await update.message.reply_text(fmt_files(rows))


async def system_health(update: Update, context: ContextTypes.DEFAULT_TYPE):
    accounts = get_accounts()
    balances = get_balances()
    ledger = ledger_last(10)
    files = scan_cd()

    msg = (
        "🧠 OMEGA CEO SNAPSHOT\n\n"
        f"Accounts: {len(accounts)}\n"
        f"Balances: {len(balances)}\n"
        f"Ledger Rows (sample): {len(ledger)}\n"
        f"Files: {len(files)}\n"
    )

    await update.message.reply_text(msg)

