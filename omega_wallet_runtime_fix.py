def hydrate_session(db, telegram_uid, session):
    cur = db.cursor()

    # 1. Get account
    cur.execute("""
        SELECT id, owner_name
        FROM accounts
        WHERE telegram_uid = %s
        LIMIT 1
    """, (telegram_uid,))
    account = cur.fetchone()

    if not account:
        session["account_id"] = None
        session["wallets"] = []
        session["active_wallet"] = None
        return session

    account_id = account[0]

    # 2. Get wallets
    cur.execute("""
        SELECT id
        FROM wallets
        WHERE account_id = %s
        ORDER BY id ASC
    """, (account_id,))
    wallets = cur.fetchall()

    wallet_ids = [w[0] for w in wallets]

    # 3. Inject session
    session["account_id"] = account_id
    session["wallets"] = wallet_ids
    session["active_wallet"] = wallet_ids[0] if wallet_ids else None

    return session
