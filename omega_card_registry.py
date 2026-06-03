import sqlite3
import uuid

DB = "omega_cards.db"

def init_cards():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS cards (
        card_id TEXT PRIMARY KEY,
        stripe_card_id TEXT,
        wallet_id TEXT,
        status TEXT,
        created_at TEXT
    )
    """)

    conn.commit()
    conn.close()


def register_card(card_id, stripe_card_id, treasury_account):
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        INSERT INTO cards (
            card_id, stripe_card_id, wallet_id, status, created_at
        ) VALUES (?, ?, ?, ?, datetime('now'))
    """, (
        card_id,
        stripe_card_id,
        treasury_account,   # MUST BE UUID WALLET, NOT STRING LABEL
        "ISSUED"
    ))

    conn.commit()
    conn.close()
