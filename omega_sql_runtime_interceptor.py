#!/usr/bin/env python3

import psycopg2
import uuid
import logging

logging.basicConfig(
    filename="omega_sql_runtime.log",
    level=logging.INFO,
    format="%(asctime)s | %(message)s"
)

def normalize_query(query: str) -> str:
    # fix NULLS LAST drift
    query = query.replace("NULLS LAST", "")
    query = query.replace("NULLS FIRST", "")

    # normalize ordering safety
    query = query.replace("ORDER BY created_at DESC", "ORDER BY created_at DESC")
    query = query.replace("ORDER BY created_at ASC", "ORDER BY created_at ASC")

    return query


def normalize_params(params):
    if not params:
        return params

    fixed = []
    for p in params:
        # UUID safety coercion
        if isinstance(p, str):
            try:
                uuid.UUID(p)
                fixed.append(str(p))
            except Exception:
                fixed.append(p)
        else:
            fixed.append(p)

    return tuple(fixed)


class OmegaCursorWrapper:
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=None):
        safe_query = normalize_query(query)
        safe_params = normalize_params(params)

        logging.info("SQL => %s", safe_query)

        try:
            if safe_params:
                return self._cursor.execute(safe_query, safe_params)
            return self._cursor.execute(safe_query)
        except Exception as e:
            logging.error("SQL ERROR => %s | %s", safe_query, str(e))
            raise

    def __getattr__(self, item):
        return getattr(self._cursor, item)


class OmegaConnectionWrapper:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return OmegaCursorWrapper(self._conn.cursor())

    def __getattr__(self, item):
        return getattr(self._conn, item)


def connect(*args, **kwargs):
    conn = psycopg2.connect(*args, **kwargs)
    return OmegaConnectionWrapper(conn)
