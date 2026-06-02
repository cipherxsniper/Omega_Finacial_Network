# Genesis is NOT special logic in balances
# It is just a wallet in ledger_events truth system

GENESIS_ALIAS = ["GENESIS", "ROOT", "MASTER"]

def is_genesis(wallet_name):
    return wallet_name.upper() in GENESIS_ALIAS
