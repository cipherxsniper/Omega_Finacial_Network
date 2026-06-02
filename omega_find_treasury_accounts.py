import json
import sqlite3
import os

KEYWORDS = [
    "treasury",
    "thomas",
    "harvey",
    "omega",
    "system",
    "reserve",
    "admin",
    "root"
]

def match_keywords(text):
    if not text:
        return False
    t = str(text).lower()
    return any(k in t for k in KEYWORDS)

def scan_sqlite(db_path):
    matches = []
    if not os.path.exists(db_path):
        return matches

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    try:
        tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for (table,) in tables:
            try:
                rows = cur.execute(f"SELECT * FROM {table}").fetchall()
                for row in rows:
                    if any(match_keywords(col) for col in row):
                        matches.append({"table": table, "row": row})
            except:
                continue
    except:
        pass

    conn.close()
    return matches

def scan_json(path):
    matches = []
    if not os.path.exists(path):
        return matches

    try:
        data = json.load(open(path))
        def walk(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if match_keywords(k) or match_keywords(v):
                        matches.append((k, v))
                    walk(v)
            elif isinstance(obj, list):
                for i in obj:
                    walk(i)
        walk(data)
    except:
        pass

    return matches


if __name__ == "__main__":
    sources = [
        "omega_bank.db",
        "omega_ledger.db",
        "billing.db",
        "external_accounts.db",
        "omega_accounts.json",
        "omega_wallets.json",
        "omega_ledger.json"
    ]

    all_matches = {}

    for s in sources:
        if s.endswith(".db"):
            all_matches[s] = scan_sqlite(s)
        else:
            all_matches[s] = scan_json(s)

    print("\n🔍 TREASURY / SYSTEM ACCOUNTS FOUND:\n")
    for src, items in all_matches.items():
        if items:
            print(f"\n📂 {src}")
            for item in items:
                print(item)

