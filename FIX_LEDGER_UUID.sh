#!/data/data/com.termux/files/usr/bin/bash

FILE="omega_ledger_post.py"

sed -i "s/'test_001'/str(uuid.uuid4())/g" $FILE
sed -i "s/\"test_001\"/str(uuid.uuid4())/g" $FILE

echo "✔ UUID EVENT FIX APPLIED"
