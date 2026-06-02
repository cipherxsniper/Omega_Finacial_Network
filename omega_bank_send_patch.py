from omega_bank_core_patch import resolve_wallet, tx_hash


def run_transfer(cur, from_input, to_input, amount):
    from_wallet = resolve_wallet(cur, from_input)
    to_wallet = resolve_wallet(cur, to_input)

    # optional: fetch last TX for chaining
    cur.execute("SELECT id FROM ledger_events ORDER BY created_at DESC LIMIT 1")
    prev = cur.fetchone()
    prev_tx = prev[0] if prev else "GENESIS"

    txid = f"TX_{tx_hash(prev_tx, from_wallet, to_wallet, amount)[:16]}"

    # DEBIT
    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
        VALUES (?, 'DEBIT', ?, ?, CURRENT_TIMESTAMP)
    """, (from_wallet, amount, txid))

    # CREDIT
    cur.execute("""
        INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
        VALUES (?, 'CREDIT', ?, ?, CURRENT_TIMESTAMP)
    """, (to_wallet, amount, txid))

    print(f"🔁 SENT {amount}")
    print(f"FROM: {from_input}")
    print(f"TO: {to_input}")
    print(f"TX: {txid}")
