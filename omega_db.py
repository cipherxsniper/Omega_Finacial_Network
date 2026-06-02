#!/usr/bin/env python3
"""
OMEGA DB CORE
Single source of truth for ALL PostgreSQL connections.
NO dbname hacks. NO broken DSN parsing.
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL missing")

def conn():
    """
    Correct psycopg2 usage:
    - Accept full DSN string ONLY
    - NEVER pass dbname manually
    """
    return psycopg2.connect(DATABASE_URL)
