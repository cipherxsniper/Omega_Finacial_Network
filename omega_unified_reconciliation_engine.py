#!/usr/bin/env python3
import os
import psycopg2
from decimal import Decimal
from collections import defaultdict

BANK_DB = os.getenv("BANK_DB_DSN", "dbname=omega_bank host=localhost port=5432")
LEDGER_DB = os.getenv("LEDGER_DB_DSN", "dbname=omega_ledger host=localhost port=5432")

GENESIS_WALLET = os.getenv("OMEGA_GENESIS_WALLET", "OMEGA_SYSTEM_TREASURY")

# -----------------------------
# DB CONNECTIONS
# -----------------------------
def bank_conn():
    return psycopg2.connect(BANK_DB)

def ledger_conn():
    return psycopg2.connect(LEDGER_DB)

# -----------------------------
# SCAN BANK ACCOUNTS
# -----------------------------
def scan_bank_accounts():
    conn = bank_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, owner_name
        FROM accounts
    """)
    rows = cur.fetchall()
    conn.close()

    accounts = []
    for r in rows:
        accounts.append({
            "wallet_id": r[0],
            "owner": r[1],
            "source": "BANK"
        })
    return accounts

# -----------------------------
# SCAN LEDGER STATE
# -----------------------------
def scan_ledger_balances():
    conn = ledger_conn()
    cur = conn.cursor()

    # IMPORTANT: your schema uses debit_account / credit_account
    cur.execute("""
        SELECT credit_account, debit_account, amount
        FROM ledger_entries
    """)

    rows = cur.fetchall()
    conn.close()

    balances = defaultdict(Decimal)

    for credit, debit, amount in rows:
        amount = Decimal(str(amount))

        if credit:
            balances[credit] += amount
        if debit:
            balances[debit] -= amount

    return balances

# -----------------------------
# RECONCILIATION ENGINE
# -----------------------------
def reconcile():
    bank_accounts = scan_bank_accounts()
    ledger_balances = scan_ledger_balances()

    unified = []
    total_liquidity = Decimal("0")

    print("\n==============================")
    print("🏦 OMEGA UNIFIED RECONCILIATION ENGINE")
    print("==============================\n")

    for acc in bank_accounts:
        wid = acc["wallet_id"]
        ledger_bal = ledger_balances.get(wid, Decimal("0"))

        # BANK SIDE (you currently trust this — temporary)
        conn = bank_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT available_balance
            FROM wallets
            WHERE id = %s
        """, (wid,))
        row = cur.fetchone()
        conn.close()

        bank_bal = Decimal(str(row[0])) if row else Decimal("0")

        drift = bank_bal - ledger_bal

        unified.append({
            "wallet": wid,
            "owner": acc["owner"],
            "bank": bank_bal,
            "ledger": ledger_bal,
            "drift": drift
        })

        total_liquidity += ledger_bal

    # -----------------------------
    # PRINT REPORT
    # -----------------------------
    print(f"💰 TOTAL LEDGER LIQUIDITY: {total_liquidity}\n")

    print("WALLET RECONCILIATION")
    print("-" * 90)

    for u in unified:
        status = "OK" if u["drift"] == 0 else "⚠ DRIFT"
        print(
            f"{u['owner']:<25} "
            f"BANK {u['bank']:>12} | "
            f"LEDGER {u['ledger']:>12} | "
            f"DRIFT {u['drift']:>12} | "
            f"{status}"
        )

    print("-" * 90)

    # -----------------------------
    # GENESIS CHECK
    # -----------------------------
    genesis = next((u for u in unified if GENESIS_WALLET in u["owner"] or GENESIS_WALLET == u["wallet"]), None)

    if genesis:
        print("\n🔱 GENESIS WALLET")
        print(f"Owner: {genesis['owner']}")
        print(f"Bank : {genesis['bank']}")
        print(f"Ledger: {genesis['ledger']}")
        print(f"Drift: {genesis['drift']}")

    print("\n==============================")
    print("END RECONCILIATION")
    print("==============================\n")


if __name__ == "__main__":
    reconcile()
