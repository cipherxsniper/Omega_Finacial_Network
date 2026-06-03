#!/data/data/com.termux/files/usr/bin/bash

FILE="omega_ledger_post.py"

sed -i "s/psycopg2.connect(DB_NAME)/psycopg2.connect(\"dbname=omega_bank user=postgres host=localhost\")/g" $FILE

echo "✔ DB DSN FIXED"
