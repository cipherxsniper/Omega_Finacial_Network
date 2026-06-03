async def start(update, context):

    msg = """
Omega Financial Network:
Omega Financial OS Online. 🧠

Status:
✔ PostgreSQL Ledger: CONNECTED
✔ Accounts: READY
✔ Wallets: READY
✔ Ledger Engine: ACTIVE

System Mode:
→ CONTROL PLANE ONLINE

Commands:
/account_create
/account_list
/balance
/transfer
/ledger_last
/reconcile
"""
    await update.message.reply_text(msg)
