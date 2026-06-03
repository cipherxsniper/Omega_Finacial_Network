#!/bin/bash

FILE="ai.py"

awk '
/async def unknown/ {
    print "async def router(update, context):"
    print "    text = update.message.text"
    print "    chat_id = update.effective_chat.id"
    print ""
    print "    if text == \"💰 Balance\":"
    print "        return await balance(update, context)"
    print ""
    print "    if text == \"💸 Transfer\":"
    print "        return await transfer(update, context)"
    print ""
    print "    if text == \"📜 History\":"
    print "        from omega_control_plane_api import get_transaction_history"
    print "        data = get_transaction_history(str(chat_id))"
    print "        return await update.message.reply_text(str(data))"
    print ""
    print "    if text == \"💳 Card\":"
    print "        from omega_treasury_card_engine import issue_treasury_card"
    print "        card = issue_treasury_card(str(chat_id))"
    print "        return await update.message.reply_text(str(card))"
    print ""
    print "    if text == \"⚙ CI Status\":"
    print "        return await update.message.reply_text(\"CI RUNNING\")"
    print ""
    print "    return await unknown(update, context)"
    skip=1
    next
}
{ print $0 }
' "$FILE" > tmp_ai.py && mv tmp_ai.py "$FILE"

echo "✔ TELEGRAM ROUTER INSTALLED"
