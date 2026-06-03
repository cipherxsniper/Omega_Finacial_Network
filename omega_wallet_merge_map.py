GENESIS = "f567c9e1-561d-4adb-8ff2-accbe43f3fbc"

MERGE_MAP = {
    "OMEGA_TREASURY": GENESIS,
    "OMEGA_RESERVE": GENESIS,
    "OMEGA_INVESTMENT": GENESIS,
    "OMEGA_CREDIT": GENESIS,
    "THOMAS_LH": GENESIS
}

def resolve(wallet):
    return MERGE_MAP.get(wallet, wallet)
