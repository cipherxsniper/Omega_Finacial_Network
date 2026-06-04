import psycopg2
import sys

DB_LEDGER = "dbname=omega_ledger user=postgres password=postgres host=localhost"
DB_BANK   = "dbname=omega_bank user=postgres password=postgres host=localhost"

def q(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()

def safe_float(x):
    return float(x) if x is not None else 0.0

def main():
    ledger = psycopg2.connect(DB_LEDGER)
    bank = psycopg2.connect(DB_BANK)

    print("\n=== OMEGA END-TO-END RECONCILIATION TEST ===\n")

    l_total = q(ledger, "SELECT COALESCE(SUM(balance), 0) FROM ledger_balances_mv;")[0][0]
    b_total = q(bank, "SELECT COALESCE(SUM(available_balance), 0) FROM wallets;")[0][0]

    l_total = safe_float(l_total)
    b_total = safe_float(b_total)

    print(f"Ledger Total: {l_total}")
    print(f"Bank Total:   {b_total}")

    drift = b_total - l_total

    print(f"\nDRIFT: {drift}")

    if abs(drift) < 0.01:
        print("\nOK: SYSTEM CONSISTENT")
        sys.exit(0)
    else:
        print("\nFAIL: SYSTEM DRIFT DETECTED")
        sys.exit(1)

if __name__ == "__main__":
    main()
