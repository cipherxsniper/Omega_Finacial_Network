def normalize_input(x):
    return str(x).strip().upper()

# patch safe wrapper
def safe_send(cur, from_id, to_id, amount, resolve_wallet):
    from_id = normalize_input(from_id)
    to_id = normalize_input(to_id)

    from_wallet = resolve_wallet(cur, from_id)
    to_wallet = resolve_wallet(cur, to_id)

    return from_wallet, to_wallet, amount
