from decimal import Decimal
import hashlib

# =========================
# 💰 MONEY FORMAT (USD)
# =========================
def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


# =========================
# 🧠 BALANCE ENGINE (SOURCE OF TRUTH)
# =========================
def compute_balance(cur, wallet_id):
    cur.execute("""
        SELECT direction, amount
        FROM ledger_events
        WHERE wallet_id = ?
    """, (wallet_id,))

    rows = cur.fetchall()

    balance = Decimal("0.00")

    for direction, amount in rows:
        amount = Decimal(str(amount))

        if direction == "CREDIT":
            balance += amount
        else:
            balance -= amount

    return balance


# =========================
# 🧭 SMART WALLET RESOLVER
# =========================
def resolve_wallet(cur, input_id):
    input_id_raw = input_id
    input_id = input_id.upper()

    # GENESIS shortcuts
    if input_id in ["GENESIS", "ROOT", "MASTER"]:
        cur.execute("SELECT id FROM wallets WHERE name = 'GENESIS'")
        row = cur.fetchone()
        if row:
            return row[0]

    # exact match
    cur.execute("SELECT id FROM wallets WHERE id = ?", (input_id_raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # prefix match
    cur.execute("SELECT id FROM wallets WHERE id LIKE ?", (f"{input_id_raw}%",))
    row = cur.fetchone()
    if row:
        return row[0]

    # alias match
    cur.execute("SELECT id FROM wallets WHERE UPPER(name) = ?", (input_id,))
    row = cur.fetchone()
    if row:
        return row[0]

    raise Exception(f"Wallet not found: {input_id_raw}")


# =========================
# 🔐 TX HASH (CHAIN OPTIONAL)
# =========================
def tx_hash(prev_tx, wallet_from, wallet_to, amount):
    raw = f"{prev_tx}:{wallet_from}:{wallet_to}:{amount}"
    return hashlib.sha256(raw.encode()).hexdigest()
