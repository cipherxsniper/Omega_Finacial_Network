LEDGER_BALANCES_SQL = """
SELECT
    account,
    SUM(CASE WHEN credit_account = account THEN amount ELSE 0 END)
  - SUM(CASE WHEN debit_account = account THEN amount ELSE 0 END)
  AS balance
FROM (
    SELECT credit_account AS account, debit_account, credit_account, amount
    FROM ledger_entries
) t
GROUP BY account;
"""
