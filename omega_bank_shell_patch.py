import sqlite3
from datetime import datetime, timezone
import uuid
from omega_wallet_merge_map import resolve

DB = "omega_bank.db"

class OmegaBankShell:

    def _conn(self):
        return sqlite3.connect(DB)

    def send(self, from_wallet, to_wallet, amount):

        from_wallet = resolve(from_wallet)
        to_wallet = resolve(to_wallet)

        conn = self._conn()
        cur = conn.cursor()

        ts = datetime.now(timezone.utc).timestamp()
        tx = f"TX_{uuid.uuid4()}"

        cur.execute("""
            INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
            VALUES (?, 'DEBIT', ?, ?, ?)
        """, (from_wallet, amount, tx, ts))

        cur.execute("""
            INSERT INTO ledger_events (wallet_id, direction, amount, tx_id, created_at)
            VALUES (?, 'CREDIT', ?, ?, ?)
        """, (to_wallet, amount, tx, ts))

        conn.commit()
        conn.close()

        print("🔁 TRANSFER EXECUTED (MERGED LEDGER)")
        print(f"FROM: {from_wallet}")
        print(f"TO: {to_wallet}")
        print(f"AMOUNT: {amount}")
        print(f"TX: {tx}")

    def balance(self):
        conn = self._conn()
        cur = conn.cursor()

        cur.execute("""
            SELECT wallet_id,
                   SUM(CASE WHEN direction='CREDIT' THEN amount ELSE -amount END)
            FROM ledger_events
            GROUP BY wallet_id
        """)

        print("💰 LEDGER BALANCE VIEW")
        for row in cur.fetchall():
            print(row)

        conn.close()

    def ledger(self):
        conn = self._conn()
        cur = conn.cursor()

        cur.execute("""
            SELECT wallet_id, direction, amount, tx_id, created_at
            FROM ledger_events
            ORDER BY created_at DESC
        """)

        print("📒 LEDGER STREAM")
        for row in cur.fetchall():
            print(row)

        conn.close()
