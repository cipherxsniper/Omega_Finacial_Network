import json

def pg(v):
    if v is None:
        return None
    if isinstance(v, dict) or isinstance(v, list):
        return json.dumps(v)
    return v
