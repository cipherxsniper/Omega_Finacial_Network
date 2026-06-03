#!/bin/bash

FILE="ai.py"

awk '
/if text == "💳 Card":/ {
    print $0
    print "        from omega_treasury_card_engine import issue_treasury_card"
    print "        card = issue_treasury_card(str(chat_id))"
    print "        await update.message.reply_text(json.dumps(card, indent=2))"
    skip=1
    next
}
{ print $0 }
' "$FILE" > ai_tmp.py && mv ai_tmp.py "$FILE"

echo "✔ CARD AUTO-ISSUE + TREASURY LINK ACTIVE"
