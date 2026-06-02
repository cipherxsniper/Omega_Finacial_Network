import ast
import sys

ALLOWED_IMPORTS = {
    "scan_ledger",
    "scan_bank",
    "build_truth_graph",
    "attach_liquidity",
    "reconcile",
    "seal_snapshot",
    "create_sink",
    "Decimal",
    "json"
}

FORBIDDEN_PATTERNS = [
    "from .* import \\*",
    "eval\\(",
    "exec\\(",
]

def validate_file(path: str):
    with open(path, "r") as f:
        tree = ast.parse(f.read())

    errors = []

    for node in ast.walk(tree):

        # block undefined runtime imports drift
        if isinstance(node, ast.ImportFrom):
            for n in node.names:
                if n.name not in ALLOWED_IMPORTS:
                    errors.append(f"UNSAFE_IMPORT: {n.name}")

        # block undefined function calls drift
        if isinstance(node, ast.Call):
            if hasattr(node.func, "id"):
                if node.func.id not in ALLOWED_IMPORTS:
                    errors.append(f"UNKNOWN_CALL: {node.func.id}")

    return errors


def enforce_runtime_guard(entry_file: str):
    errors = validate_file(entry_file)

    if errors:
        print("🔴 OMEGA DRIFT DETECTED")
        for e in errors:
            print(" -", e)
        sys.exit(1)

    print("🟢 OMEGA DRIFT CHECK: PASS")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "omega_global_truth_scanner_v3.py"
    enforce_runtime_guard(target)
