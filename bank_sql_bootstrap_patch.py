import sqlite3
from omega_sql_patch_boot import SafeCursor

DB = "omega_bank.db"

def connect():
    conn = sqlite3.connect(DB)
    return SafeCursor(conn.cursor()), conn
