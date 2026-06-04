import os

DB_NAME_LEDGER = os.getenv("OMEGA_LEDGER_DB", "omega_ledger")
DB_NAME_BANK = os.getenv("OMEGA_BANK_DB", "omega_bank")

DB_USER = os.getenv("OMEGA_DB_USER", "postgres")
DB_PASS = os.getenv("OMEGA_DB_PASS", "")
DB_HOST = os.getenv("OMEGA_DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("OMEGA_DB_PORT", "5432"))

RECONCILE_INTERVAL_SEC = int(os.getenv("OMEGA_RECON_INTERVAL", "5"))
