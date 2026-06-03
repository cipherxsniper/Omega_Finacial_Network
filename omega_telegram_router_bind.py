from telegram.ext import CommandHandler
from omega_telegram_commands import (
    balance,
    transfer,
    history,
    card,
    buy
)

def bind(app):
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("transfer", transfer))
    app.add_handler(CommandHandler("history", history))
    app.add_handler(CommandHandler("card", card))
    app.add_handler(CommandHandler("buy", buy))
