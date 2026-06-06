from omega_db import get_conn
from omega_event_router import route_event

# 🔱 BALANCE (LIVE LEDGER QUERY LATER HOOK)
def get_balance(account="TREASURY"):
    return {"balance": "LIVE_LEDGER_VIEW"}

# 🔱 REAL TRANSFER (NOW ROUTED THROUGH EVENT SYSTEM)
def transfer_funds(sender, recipient, amount):

    return route_event({
        "type": "SPEND",
        "event_id": None,
        "amount": amount,
        "merchant": recipient,
        "sender": sender
    })

def get_balance(telegram_uid=None, owner_name="Thomas Lee Harvey"):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT owner_name, available_balance, formatted_balance
        FROM omega_bank_dashboard
        WHERE owner_name = %s
    """, (owner_name,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row:
        return {"owner": row[0], "available": row[1], "formatted": row[2]}
    return {"owner": owner_name, "available": 0.0, "formatted": "$0.00"}

def transfer_funds(from_name, to_name, amount):
    return {"status": "ok", "amount": amount}
