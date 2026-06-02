from telegram.ext import CommandHandler

def register_handlers(app, account_list, balance, account_create, transfer, ledger_last, reconcile):

    app.add_handler(CommandHandler("account_create", account_create))
    app.add_handler(CommandHandler("account_list", account_list))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("transfer", transfer))
    app.add_handler(CommandHandler("ledger_last", ledger_last))
    app.add_handler(CommandHandler("reconcile", reconcile))
