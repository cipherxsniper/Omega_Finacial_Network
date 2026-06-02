from decimal import Decimal
import json
import hashlib

def sanitize_for_graph(obj):
    """
    Claude-style deterministic serializer pre-pass.
    Converts ALL non-JSON primitives into stable strings.
    """

    if isinstance(obj, Decimal):
        return str(obj)

    if isinstance(obj, dict):
        return {k: sanitize_for_graph(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [sanitize_for_graph(i) for i in obj]

    return obj


def hash_graph(graph):
    safe_graph = sanitize_for_graph(graph)
    blob = json.dumps(safe_graph, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()
