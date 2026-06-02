def resolve_wallet(cur, input_id):
    raw = str(input_id).strip()

    # 1. exact wallet id match (FAST PATH)
    cur.execute("SELECT id FROM wallets WHERE id = ?", (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # 2. case-insensitive name match (FIXED SAFE VERSION)
    cur.execute("""
        SELECT id FROM wallets
        WHERE LOWER(name) = LOWER(?)
        LIMIT 1
    """, (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # 3. alias keywords (manual financial shortcuts)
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

        # try id first
        cur.execute("SELECT id FROM wallets WHERE id = ?", (alias,))
        row = cur.fetchone()
        if row:
            return row[0]

        # try name fallback
        cur.execute("""
            SELECT id FROM wallets
            WHERE LOWER(name) = LOWER(?)
            LIMIT 1
        """, (alias,))
        row = cur.fetchone()
        if row:
            return row[0]

    # 4. prefix match (critical fix for partial IDs)
    cur.execute("""
        SELECT id FROM wallets
        WHERE id LIKE ?
        LIMIT 1
    """, (raw + "%",))
    row = cur.fetchone()
    if row:
        return row[0]

    raise Exception(f"Wallet not found: {input_id}")
