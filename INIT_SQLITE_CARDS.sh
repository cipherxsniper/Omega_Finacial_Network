#!/data/data/com.termux/files/usr/bin/bash

python3 << 'PY'
import sqlite3

conn = sqlite3.connect("omega_cards.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS cards (
    card_id TEXT PRIMARY KEY,
    stripe_card_id TEXT,
    treasury_account TEXT,
    status TEXT,
    created_at TEXT
)
""")

conn.commit()
conn.close()

print("✔ cards table initialized")
PY
