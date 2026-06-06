import psycopg2
import os

DB = os.getenv("OMEGA_BANK_DSN", "dbname=omega_bank")


def conn():
    return psycopg2.connect(DB)


def bank_status():
    return {"bank": "ONLINE"}


def bank_accounts():
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT COUNT(*) FROM accounts;")
    return {"accounts": cur.fetchone()[0]}


def bank_wallets():
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT COUNT(*) FROM wallets;")
    return {"wallets": cur.fetchone()[0]}


def bank_transactions():
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT COUNT(*) FROM transactions;")
    return {"transactions": cur.fetchone()[0]}
