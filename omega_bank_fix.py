import os
import time
import psycopg2
from termcolor import colored

DB = psycopg2.connect("dbname=omega_bank user=postgres")
cur = DB.cursor()

def rebuild():
    cur.execute("SELECT omega_rebuild_balances();")
    DB.commit()

def render():
    os.system("clear")

    rebuild()

    cur.execute("""
        SELECT
            owner_name,
            account_id,
            balance
        FROM omega_account_balances b
        LEFT JOIN accounts a ON a.id = b.account_id
        ORDER BY balance DESC;
    """)

    rows = cur.fetchall()

    print(colored("\n===== OMEGA BANK LIVE STREAM =====\n", "cyan"))

    total = 0.0

    for owner, account_id, balance in rows:
        balance = float(balance or 0)
        total += balance

        color = "green"
        if balance < 0:
            color = "red"
        elif balance >= 1000000000:
            color = "yellow"

        line = f"{owner:<25} {account_id} {balance:,.2f}"
        print(colored(line, color))

    print("\n---------------------------------")
    print(colored(f"TOTAL LIQUIDITY: ${total:,.2f}", "cyan"))
    print("---------------------------------\n")


while True:
    render()
    time.sleep(2)
