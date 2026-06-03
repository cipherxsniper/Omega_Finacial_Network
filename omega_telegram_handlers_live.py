from omega_ledger_read_engine import get_balance as ledger_balance, get_history as ledger_history
from omega_control_plane_api import transfer_funds, issue_card, simulate_purchase_flow

async def balance(update, context):
    result = ledger_balance()
    await update.message.reply_text(f"BALANCE: {result['balance']}")

async def history(update, context):
    result = ledger_history()
    await update.message.reply_text(str(result))

async def transfer(update, context):
    try:
        parts = update.message.text.split()
        recipient = parts[1]
        amount = float(parts[2])

        result = transfer_funds("TREASURY", recipient, amount)
        await update.message.reply_text(str(result))

    except Exception as e:
        await update.message.reply_text(f"ERROR: {str(e)}")

async def card(update, context):
    await update.message.reply_text(str(issue_card()))

async def buy(update, context):
    await update.message.reply_text(str(simulate_purchase_flow()))
