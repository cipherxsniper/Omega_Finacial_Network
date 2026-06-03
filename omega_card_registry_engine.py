import time
import hashlib
import uuid
import sqlite3

DB = "omega_bank.db"

def get_conn():
    return sqlite3.connect(DB)

def register_card(card):
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS card_registry (
            card_id TEXT PRIMARY KEY,
            pan TEXT,
            exp TEXT,
            cvv TEXT,
            wallet_id TEXT,
            status TEXT,
            created_at REAL
        )
    """)

    cur.execute("""
        INSERT INTO card_registry (
            card_id, pan, exp, cvv, wallet_id, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        card["card_id"],
        card["pan"],
        card["exp"],
        card["cvv"],
        card["linked_account"],
        card["status"],
        card["created_at"]
    ))

    conn.commit()
    conn.close()

    return card
