import psycopg2
from omega_v5_engine_config import *

def connect(dbname):
    return psycopg2.connect(
        dbname=dbname,
        user=DB_USER,
        password=DB_PASS,
        host=DB_HOST,
        port=DB_PORT
    )

def get_conn():
    return connect("omega_bank")
