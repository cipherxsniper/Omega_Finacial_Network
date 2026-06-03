import os
import time
import psycopg2
from termcolor import colored

DB = psycopg2.connect("dbname=omega_bank user=postgres")
cur = DB.cursor()

def render():
    os.system("clear")

    cur.execute("""
        SELECT owner, currency, balance
        FROM omega_master_bank_v2
        ORDER BY balance DESC;
    """)

    rows = cur.fetchall()

    print(colored("\n===== OMEGA BANK LIVE STREAM =====\n", "cyan"))

    total = 0

    for owner, currency, balance in rows:
        total += float(balance)

        color = "green"
        if balance < 0:
            color = "red"
        elif balance > 1000000:
            color = "yellow"

        line = f"{owner:<25} {currency} {balance:,.2f}"
        print(colored(line, color))

    print("\n---------------------------------")
    print(colored(f"TOTAL LIQUIDITY: ${total:,.2f}", "cyan"))
    print("---------------------------------\n")


while True:
    render()
    time.sleep(2)
