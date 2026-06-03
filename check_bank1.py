import time
import psycopg2
from rich.console import Console
from rich.table import Table
from rich.live import Live

DB_CONFIG = {
    "dbname": "omega_bank",
    "user": "postgres",
    "password": "",
    "host": "localhost",
    "port": 5432
}

console = Console()

def fetch_data():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("""
        SELECT
            owner,
            wallet_id,
            currency,
            available_balance,
            pending_balance,
            locked_balance,
            reserved_balance,
            settled_balance
        FROM omega_master_bank
        ORDER BY settled_balance DESC;
    """)

    rows = cur.fetchall()

    cur.execute("SELECT SUM(settled_balance) FROM wallets;")
    total = cur.fetchone()[0] or 0

    conn.close()
    return rows, total


def render():
    rows, total = fetch_data()

    table = Table(title="🟣 OMEGA BANK LIVE LEDGER")

    table.add_column("OWNER", style="cyan")
    table.add_column("CURRENCY", style="green")
    table.add_column("AVAILABLE", justify="right")
    table.add_column("PENDING", justify="right")
    table.add_column("LOCKED", justify="right")
    table.add_column("SETTLED", justify="right")

    for r in rows:
        table.add_row(
            str(r[0]),
            str(r[2]),
            f"${r[3]:,.2f}",
            f"${r[4]:,.2f}",
            f"${r[5]:,.2f}",
            f"${r[7]:,.2f}"
        )

    table.caption = f"💰 TOTAL SYSTEM LIQUIDITY: ${total:,.2f}"
    return table


def live_bank():
    with Live(render(), refresh_per_second=2, console=console) as live:
        while True:
            time.sleep(2)
            live.update(render())


if __name__ == "__main__":
    live_bank()

