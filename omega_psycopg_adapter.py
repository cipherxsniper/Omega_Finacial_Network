import json

def adapt(v):
    if isinstance(v, dict):
        return json.dumps(v)
    if isinstance(v, list):
        return json.dumps(v)
    return v
