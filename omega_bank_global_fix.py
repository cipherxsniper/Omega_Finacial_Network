from decimal import Decimal
import hashlib

# =========================
# 🧠 MONEY FORMAT (USD CLEAN)
# =========================
def format_usd(amount):
    amount = Decimal(str(amount))
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    return f"{sign}${amount:,.2f} USD"


# =========================
# 🧠 BALANCE ENGINE (TRUTH ONLY)
# =========================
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


# =========================
# 🧭 WALLET RESOLVER (FIXED + SAFE)
# =========================
def resolve_wallet(cur, input_id):
    raw = str(input_id).strip()

    # exact match
    cur.execute("SELECT id FROM wallets WHERE id = ?", (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # name match (FIXED SQL SAFE)
    cur.execute("""
        SELECT id FROM wallets
        WHERE LOWER(name) = LOWER(?)
        LIMIT 1
    """, (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # aliases
    aliases = {
        "GENESIS": "GENESIS",
        "TREASURY": "OMEGA_TREASURY",
        "RESERVE": "OMEGA_RESERVE",
        "THOMAS": "THOMAS_LH",
        "ROOT": "GENESIS"
    }

    key = raw.upper()
    if key in aliases:
        alias = aliases[key]

        cur.execute("SELECT id FROM wallets WHERE id = ?", (alias,))
        row = cur.fetchone()
        if row:
            return row[0]

        cur.execute("""
            SELECT id FROM wallets
            WHERE LOWER(name) = LOWER(?)
            LIMIT 1
        """, (alias,))
        row = cur.fetchone()
        if row:
            return row[0]

    # prefix fallback
    cur.execute("""
        SELECT id FROM wallets
        WHERE id LIKE ?
        LIMIT 1
    """, (raw + "%",))
    row = cur.fetchone()
    if row:
        return row[0]

    raise Exception(f"Wallet not found: {input_id}")


# =========================
# 🔐 TX HASH (OPTIONAL CHAIN)
# =========================
def tx_hash(prev_tx, frm, to, amt):
    raw = f"{prev_tx}:{frm}:{to}:{amt}"
    return hashlib.sha256(raw.encode()).hexdigest()


# =========================
# 📊 BALANCE PRINTER (CLEAN UI)
# =========================
def print_balances(rows):
    print("🏦 OMEGA BANK BALANCES")
    print("-" * 50)

    for wallet_id, balance in rows:
        print(f"{wallet_id:<25} {format_usd(balance)}")


# =========================
# 📒 LEDGER PRINTER (CLEAN UI)
# =========================
def print_ledger(rows):
    print("📒 LEDGER (LATEST 50 TX)")
    print("-" * 50)

    for row in rows:
        wallet, direction, amount, tx, ts = row
        print(f"{tx} | {wallet} | {direction} | {format_usd(amount)}")
