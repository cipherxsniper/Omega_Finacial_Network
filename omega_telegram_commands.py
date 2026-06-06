from omega_control_plane_api import get_balance, transfer_funds
from omega_card_acquiring_engine import issue_card

def balance(update, context):
    result = get_balance()
    update.message.reply_text(
        f"💰 OMEGA BALANCE\n"
        f"Owner: {result['owner']}\n"
        f"Available: {result['formatted']}"
    )

def transfer(update, context):
    update.message.reply_text("TRANSFER MODE ACTIVE")

def history(update, context):
    from omega_db import get_conn
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT direction, amount, memo, created_at
        FROM ledger_entries
        ORDER BY created_at DESC LIMIT 5
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    if not rows:
        update.message.reply_text("No history found.")
        return
    msg = "📜 RECENT TRANSACTIONS\n"
    for r in rows:
        msg += f"\n{r[0]} ${r[1]} — {r[2]} ({str(r[3])[:10]})"
    update.message.reply_text(msg)

def card(update, context):
    c = issue_card("TREASURY")
    update.message.reply_text(
        f"💳 CARD ISSUED\n"
        f"PAN:  {c['pan']}\n"
        f"EXP:  {c['exp']}\n"
        f"CVV:  {c['cvv']}\n"
        f"Status: {c['status']}"
    )
