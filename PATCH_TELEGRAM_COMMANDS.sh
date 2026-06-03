#!/bin/bash

FILE="ai.py"

awk '
/app\.add_handler\(CommandHandler/ {
    print $0
    print "app.add_handler(CommandHandler(\"history\", balance))"
    print "app.add_handler(CommandHandler(\"card\", transfer))"
    print "app.add_handler(CommandHandler(\"start\", start))"
    next
}
{ print $0 }
' "$FILE" > tmp_ai.py && mv tmp_ai.py "$FILE"

echo "✔ TELEGRAM COMMAND SURFACE EXPANDED"
