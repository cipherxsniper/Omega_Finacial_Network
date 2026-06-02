from decimal import Decimal
from datetime import datetime
import json
import hashlib

# ─────────────────────────────
# DEEP SAFE SERIALIZER (FINAL)
# ─────────────────────────────

def deep_safe(obj):
    if isinstance(obj, Decimal):
        return float(obj)

    if isinstance(obj, datetime):
        return obj.isoformat()

    if isinstance(obj, dict):
        return {str(k): deep_safe(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [deep_safe(i) for i in obj]

    if isinstance(obj, tuple):
        return [deep_safe(i) for i in obj]

    return obj


# ─────────────────────────────
# GRAPH NORMALIZER
# ─────────────────────────────

def normalize_graph(graph):
    return deep_safe(graph)


# ─────────────────────────────
# HARD JSON ENCODER (NO EXCEPTIONS EVER)
# ─────────────────────────────

def safe_json_dumps(obj):
    return json.dumps(deep_safe(obj), sort_keys=True)


# ─────────────────────────────
# HASH ENGINE (IMMUTABLE)
# ─────────────────────────────

def hash_graph(graph):
    blob = safe_json_dumps(graph).encode()
    return hashlib.sha256(blob).hexdigest()
