def resolve_wallet(cur, input_id):
    raw = str(input_id).strip()

    # 1. exact ID
    cur.execute("SELECT id FROM wallets WHERE id = ?", (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # 2. name match
    cur.execute("""
        SELECT id FROM wallets
        WHERE LOWER(name) = LOWER(?)
        LIMIT 1
    """, (raw,))
    row = cur.fetchone()
    if row:
        return row[0]

    # 3. alias system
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

    # 4. prefix fallback
    cur.execute("""
        SELECT id FROM wallets
        WHERE id LIKE ?
        LIMIT 1
    """, (raw + "%",))

    row = cur.fetchone()
    if row:
        return row[0]

    raise Exception(f"Wallet not found: {input_id}")
