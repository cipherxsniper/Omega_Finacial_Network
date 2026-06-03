import json

def safe_sql_value(v):
    """
    psycopg2 SAFE VALUE CONVERTER
    """

    if isinstance(v, dict):
        return json.dumps(v)

    if isinstance(v, list):
        return json.dumps(v)

    return v
