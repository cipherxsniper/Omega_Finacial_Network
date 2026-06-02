import sqlite3

DB = "omega_bank.db"

TARGETS = [
    "OMEGA_TREASURY",
    "OMEGA_RESERVE",
    "OMEGA_INVESTMENT",
    "OMEGA_CREDIT",
    "THOMAS_LH",
    "Thomas Lee Harvey",
    "TREASURY",
]

def resolve_accounts():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    try:
        cur.execute("SELECT id, name FROM wallets")
        wallets = cur.fetchall()
    except:
        print("No wallets table found")
        return

    print("\n🏦 MATCHED ACCOUNTS")
    print("=" * 50)

    matched = []

    for w in wallets:
        wid, name = w
        if any(t.lower() in (name or "").lower() for t in TARGETS):
            matched.append(w)
            print(f"✔ {name} -> {wid}")

    print("\n📊 TOTAL MATCHED:", len(matched))

    conn.close()

    return matched

if __name__ == "__main__":
    resolve_accounts()

