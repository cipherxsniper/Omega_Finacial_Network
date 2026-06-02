#!/usr/bin/env python3

from omega_db import conn

def run():
    c = conn()
    cur = c.cursor()

    cur.execute("""
        SELECT a.id, a.owner_name, w.currency, w.available_balance, w.balance_lock
        FROM accounts a
        JOIN wallets w ON w.account_id = a.id
        ORDER BY w.available_balance DESC
    """)

    rows = cur.fetchall()

    print("\n================ OMEGA BANK LIVE VIEW ================\n")
    print("ACCOUNT ID | OWNER | CUR | BALANCE | STATUS\n")

    for r in rows:
        status = "FROZEN" if r[4] else "ACTIVE"
        print(f"{r[0]} | {r[1]} | {r[2]} | {r[3]} | {status}")

    c.close()

if __name__ == "__main__":
    run()
