#!/bin/bash

cat << 'PY' > omega_telegram_handlers.py

from omega_runtime_router import balance, history, transfer, card_issue

# 💰 BALANCE COMMAND
async def handle_balance(update, context):
    result = balance()
    await update.message.reply_text(f"BALANCE: {result['balance']}")

# 📜 HISTORY COMMAND
async def handle_history(update, context):
    result = history()
    await update.message.reply_text(str(result))

# 💸 TRANSFER COMMAND
async def handle_transfer(update, context):
    try:
        parts = update.message.text.split()
        recipient = parts[1]
        amount = float(parts[2])

        result = transfer("TREASURY", recipient, amount)
        await update.message.reply_text(str(result))

    except Exception as e:
        await update.message.reply_text(f"ERROR: {e}")

# 💳 CARD COMMAND
async def handle_card(update, context):
    result = card_issue()
    await update.message.reply_text(str(result))

# 🧠 TEXT ROUTER (IMPORTANT FIX)
async def handle_text(update, context):
    text = update.message.text.lower()

    if "balance" in text:
        return await handle_balance(update, context)

    if "history" in text:
        return await handle_history(update, context)

    if "transfer" in text:
        return await handle_transfer(update, context)

    if "card" in text:
        return await handle_card(update, context)

PY

echo "✔ TELEGRAM HANDLERS HARD-BOUND TO SINGLE ROUTER"
