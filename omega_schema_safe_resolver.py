from decimal import Decimal

# ===============================
# SAFE SCHEMA INTROSPECTION CORE
# ===============================

def get_columns(cur, table):
    cur.execute(f"""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = %s
    """, (table,))
    return [r[0] for r in cur.fetchall()]


def pick_first(cols, candidates):
    """
    Deterministic schema resolver:
    NEVER assume column names.
    """
    lower_map = {c.lower(): c for c in cols}

    for c in candidates:
        if c in lower_map:
            return lower_map[c]
    return None


def safe_decimal(val):
    try:
        if val is None:
            return Decimal("0")
        return Decimal(str(val))
    except:
        return Decimal("0")


# ===============================
# GLOBAL POSTGRES SCANNER (FIXED)
# ===============================

def scan_postgres(conn, table):
    cur = conn.cursor()
    cols = get_columns(cur, table)

    if not cols:
        return {}, []

    id_col = pick_first(cols, ["wallet_id", "account_id", "id"])
    bal_col = pick_first(cols, ["balance", "amount", "usd_balance", "total", "value"])

    if not id_col:
        return {}, cols

    # SAFE QUERY (NO HARD ASSUMPTIONS)
    query = f"SELECT {id_col}" + (f", {bal_col}" if bal_col else "") + f" FROM {table}"
    cur.execute(query)

    rows = cur.fetchall()

    accounts = {}

    for r in rows:
        acc_id = str(r[0])
        bal = Decimal("0")

        if len(r) > 1:
            bal = safe_decimal(r[1])

        accounts[acc_id] = accounts.get(acc_id, Decimal("0")) + bal

    return accounts, cols
