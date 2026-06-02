# ===============================
# OMEGA BANK CLI - FINAL PATCH
# FIXES:
# - USD formatting
# - wallet resolver
# - SQL ORDER BY crash
# - ledger formatting
# ===============================

from decimal import Decimal
import hashlib

# -------------------------------
# MONEY FORMAT (FORCE GLOBAL)
# -------------------------------
def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


# -------------------------------
# FIX SQL SAFETY
# -------------------------------
def safe_query_accounts(query):
    return query.replace("ORDER BY created_at DESC NULLS LAST",
                         "ORDER BY created_at DESC")


def safe_query_ledger(query):
    return query.replace("ORDER BY created_at DESC NULLS LAST",
                         "ORDER BY created_at DESC")


# -------------------------------
# WALLET RESOLVER (FIXED)
# -------------------------------
def resolve_wallet(cur, input_id):
    raw = str(input_id).strip()

    cur.execute("SELECT id FROM wallets WHERE id = ?", (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute("""
        SELECT id FROM wallets
        WHERE LOWER(name) = LOWER(?)
        LIMIT 1
    """, (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    aliases = {
        "GENESIS": "GENESIS",
        "TREASURY": "OMEGA_TREASURY",
        "RESERVE": "OMEGA_RESERVE",
        "THOMAS": "THOMAS_LH",
        "ROOT": "GENESIS"
    }

    key = raw.upper()
    if key in aliases:
        return aliases[key]

    cur.execute("""
        SELECT id FROM wallets
        WHERE id LIKE ?
        LIMIT 1
    """, (raw + "%",))
    row = cur.fetchone()
    if row:
        return row[0]

    raise Exception(f"Wallet not found: {input_id}")


# -------------------------------
# BALANCE ENGINE (SOURCE OF TRUTH)
# -------------------------------
def compute_balance(cur, wallet_id):
    cur.execute("""
        SELECT direction, amount
        FROM ledger_events
        WHERE wallet_id = ?
    """, (wallet_id,))

    rows = cur.fetchall()
    bal = Decimal("0.00")

    for direction, amount in rows:
        amount = Decimal(str(amount))
        if direction == "CREDIT":
            bal += amount
        else:
            bal -= amount

    return bal


# -------------------------------
# LEDGER HASH (OPTIONAL FUTURE)
# -------------------------------
def tx_hash(prev_tx, frm, to, amount):
    raw = f"{prev_tx}:{frm}:{to}:{amount}"
    return hashlib.sha256(raw.encode()).hexdigest()
