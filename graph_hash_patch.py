from graph_serializer import sanitize
import json, hashlib


def hash_graph(graph):
    safe = sanitize(graph)
    blob = json.dumps(safe, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()
