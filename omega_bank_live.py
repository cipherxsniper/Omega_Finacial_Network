import os
import time
import psycopg2
from termcolor import colored

DB = psycopg2.connect("dbname=omega_bank user=postgres")
cur = DB.cursor()

def render():
    os.system("clear")

    cur.execute("""
        SELECT
            COALESCE(a.owner_name, 'OMEGA_GENESIS') AS owner,
            w.id AS wallet_id,
            w.currency,
            COALESCE(b.balance, 0)::NUMERIC(20,2) AS balance
        FROM wallets w
        LEFT JOIN omega_account_balances b
            ON b.account_id = w.account_id
        LEFT JOIN accounts a
            ON a.id = w.account_id
        ORDER BY balance DESC;
    """)

    rows = cur.fetchall()

    print(colored("\n===== OMEGA BANK LIVE STREAM =====\n", "cyan"))

    total = 0

    for owner, wallet_id, currency, balance in rows:
        balance = float(balance or 0)
        total += balance

        if balance < 0:
            color = "red"
        elif balance > 1000000000:
            color = "yellow"
        else:
            color = "green"

        line = f"{owner:<25} {currency} {balance:,.2f}"
        print(colored(line, color))

    print("\n---------------------------------")
    print(colored(f"TOTAL LIQUIDITY: ${total:,.2f}", "cyan"))
    print("---------------------------------\n")


if __name__ == "__main__":
    while True:
        render()
        time.sleep(2)
