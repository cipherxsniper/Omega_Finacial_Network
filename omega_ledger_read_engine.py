import psycopg2

DB = "omega_bank"

def get_db():
    return psycopg2.connect(DB)

# 🔱 REAL BALANCE FROM LEDGER_POSTINGS
def get_balance(account_id=None):
    conn = get_db()
    cur = conn.cursor()

    if account_id:
        cur.execute("""
            SELECT
                SUM(CASE WHEN direction='CREDIT' THEN amount ELSE -amount END)
            FROM ledger_postings
            WHERE account_id = %s
        """, (account_id,))
    else:
        cur.execute("""
            SELECT
                SUM(CASE WHEN direction='CREDIT' THEN amount ELSE -amount END)
            FROM ledger_postings
        """)

    result = cur.fetchone()[0] or 0
    conn.close()

    return {"balance": float(result)}

# 🔱 REAL HISTORY FROM LEDGER
def get_history(account_id=None, limit=20):
    conn = get_db()
    cur = conn.cursor()

    if account_id:
        cur.execute("""
            SELECT event_id, account_type, direction, amount, created_at
            FROM ledger_postings
            WHERE account_id = %s
            ORDER BY created_at DESC
            LIMIT %s
        """, (account_id, limit))
    else:
        cur.execute("""
            SELECT event_id, account_type, direction, amount, created_at
            FROM ledger_postings
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))

    rows = cur.fetchall()
    conn.close()

    return [
        {
            "event_id": r[0],
            "type": r[1],
            "direction": r[2],
            "amount": float(r[3]),
            "created_at": str(r[4])
        }
        for r in rows
    ]
