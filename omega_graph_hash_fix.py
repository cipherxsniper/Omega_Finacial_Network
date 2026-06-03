from graph_serializer import sanitize
import json
import hashlib


def hash_graph(graph):
    safe_graph = sanitize(graph)
    blob = json.dumps(safe_graph, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()
