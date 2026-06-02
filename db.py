import psycopg2
import os

def get_conn():
    return psycopg2.connect(
        dbname=os.getenv("OMEGA_DB", "omega_ledger"),
        user=os.getenv("OMEGA_DB_USER", "omega"),
        password=os.getenv("OMEGA_DB_PASS", ""),
        host=os.getenv("OMEGA_DB_HOST", "localhost"),
        port=os.getenv("OMEGA_DB_PORT", "5432"),
    )
