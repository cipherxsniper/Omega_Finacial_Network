from decimal import Decimal

def resolve_wallet(cur, input_id):
    raw = str(input_id).strip().upper()

    # 1. direct wallet id
    cur.execute("SELECT id FROM wallets WHERE id = ?", (input_id,))
    row = cur.fetchone()
    if row:
        return row[0]

    # 2. name match (case insensitive)
    cur.execute("""
        SELECT id FROM wallets
        WHERE UPPER(name) = ?
        LIMIT 1
    """, (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # 3. HARD ALIAS FIX (CRITICAL)
    aliases = {
        "GENESIS": "GENESIS",
        "TREASURY": "OMEGA_TREASURY",
        "OMEGA_TREASURY": "OMEGA_TREASURY",
        "RESERVE": "OMEGA_RESERVE",
        "OMEGA_RESERVE": "OMEGA_RESERVE",
        "THOMAS": "THOMAS_LH",
        "THOMAS_LH": "THOMAS_LH",
        "ROOT": "GENESIS",
        "MASTER": "GENESIS"
    }

    if raw in aliases:
        resolved = aliases[raw]

        cur.execute("SELECT id FROM wallets WHERE id = ?", (resolved,))
        row = cur.fetchone()
        if row:
            return row[0]

        cur.execute("SELECT id FROM wallets WHERE UPPER(name) = ?", (resolved,))
        row = cur.fetchone()
        if row:
            return row[0]

    # 4. prefix match fallback
    cur.execute("""
        SELECT id FROM wallets
        WHERE id LIKE ?
        LIMIT 1
    """, (input_id + "%",))
    row = cur.fetchone()
    if row:
        return row[0]

    raise Exception(f"Wallet not found: {input_id}")
