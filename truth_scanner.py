import psycopg2

BANK_DB = "omega_bank"
LEDGER_DB = "omega_ledger"


def query(db, sql):
    conn = psycopg2.connect(database=db)
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [desc[0] for desc in cur.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]


def scan_bank():
    return query(BANK_DB, "SELECT * FROM accounts;")


def scan_ledger():
    return query(LEDGER_DB, "SELECT * FROM ledger_entries;")


def scan_fx():
    try:
        return query(LEDGER_DB, "SELECT * FROM fx_logs;")
    except Exception:
        return []   # FIX: no table crash


def scan_all_sources():
    return {
        "bank": scan_bank(),
        "ledger": scan_ledger(),
        "fx": scan_fx()
    }
