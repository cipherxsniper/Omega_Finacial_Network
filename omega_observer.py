import time
import sqlite3

DB = "omega_bank.db"

def observe():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    last = 0

    print("👁 OMEGA LEDGER OBSERVER STARTED\n")

    while True:
        cur.execute("""
            SELECT id, wallet_id, direction, amount, tx_id
            FROM ledger_events
            WHERE id > ?
            ORDER BY id ASC
        """, (last,))

        rows = cur.fetchall()

        for r in rows:
            last = r[0]
            print(f"FLOW: {r[1]} | {r[2]} | {r[3]} | TX:{r[4]}")

        time.sleep(1)

if __name__ == "__main__":
    observe()
