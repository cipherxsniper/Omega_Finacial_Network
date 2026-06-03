import json

def sql_safe(v):
    """
    FORCE psycopg2 SAFE TYPES ONLY
    """
    if isinstance(v, dict):
        return json.dumps(v)

    if isinstance(v, list):
        return json.dumps(v)

    if v is None:
        return None

    return v


def safe_execute(cur, query, params):
    """
    NEVER ALLOW RAW DICTS INTO SQL
    """

    cleaned = tuple(sql_safe(p) for p in params)
    return cur.execute(query, cleaned)
