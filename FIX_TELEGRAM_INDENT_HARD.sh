#!/bin/bash

FILE="ai.py"

# 🔱 HARD NORMALIZE INDENTATION (NO PARTIAL PATCHING)
python3 - << 'PY'
from pathlib import Path

p = Path("ai.py")
lines = p.read_text().splitlines()

clean = []
for line in lines:
    clean.append(line.rstrip())

p.write_text("\n".join(clean) + "\n")
PY

# 🔱 REBUILD HANDLER BLOCK CLEANLY
awk '
BEGIN {skip=0}

/app\.add_handler/ {
    if (!skip) {
        print "    app.add_handler(CommandHandler(\"start\", start))"
        print "    app.add_handler(CommandHandler(\"balance\", balance))"
        print "    app.add_handler(CommandHandler(\"transfer\", transfer))"
        print "    app.add_handler(CommandHandler(\"history\", balance))"
        print "    app.add_handler(CommandHandler(\"card\", transfer))"
        print "    app.add_handler(CallbackQueryHandler(button_callback_handler))"
        print "    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, router))"
        print "    app.add_handler(MessageHandler(filters.COMMAND, unknown))"
        skip=1
    }
    next
}

{ print }
' ai.py > tmp_ai.py && mv tmp_ai.py ai.py

echo "✔ INDENTATION FULL RESET COMPLETE"
