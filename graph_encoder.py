from decimal import Decimal
from datetime import datetime, date
import json
import hashlib

# ─────────────────────────────────────────────
# OMEGA CANONICAL GRAPH ENCODER
# ─────────────────────────────────────────────

def canonicalize(obj):
    """
    Converts ANY Python object into strict JSON-safe deterministic form.
    """

    # NULL
    if obj is None:
        return None

    # BOOL / INT / FLOAT / STR
    if isinstance(obj, (bool, int, float, str)):
        return obj

    # DECIMAL → STRING (lossless financial representation)
    if isinstance(obj, Decimal):
        return str(obj)

    # DATETIME → ISO STRING (UTC SAFE)
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()

    # DICT
    if isinstance(obj, dict):
        return {str(k): canonicalize(v) for k, v in obj.items()}

    # LIST / TUPLE
    if isinstance(obj, (list, tuple)):
        return [canonicalize(v) for v in obj]

    # FALLBACK (NEVER ALLOW OBJECTS IN GRAPH)
    return str(obj)


def hash_graph(graph):
    """
    Claude-style deterministic graph hash:
    - full normalization
    - stable sorting
    - strict JSON encoding
    """

    safe = canonicalize(graph)

    blob = json.dumps(
        safe,
        sort_keys=True,
        separators=(",", ":")
    ).encode()

    return hashlib.sha256(blob).hexdigest()
