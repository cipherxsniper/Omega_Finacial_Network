# Replace old sanitize import usage manually

echo "UPDATE omega_graph_compiler.py:
Replace:
    def sanitize(...)
WITH:
    from graph_serializer import sanitize"
