#!/bin/bash

FILE="ai.py"

# 🔱 ENSURE ALL HANDLERS ARE IN GLOBAL SCOPE (NO LOCAL LOSS)
python3 - << 'PY'
from pathlib import Path

p = Path("ai.py")
lines = p.read_text().splitlines()

required_imports = [
    "from omega_control_plane_api import get_balance",
    "from omega_control_plane_api import transfer_funds",
]

# ensure imports exist at top
text = "\n".join(lines)

for imp in required_imports:
    if imp not in text:
        lines.insert(0, imp)

p.write_text("\n".join(lines) + "\n")
PY

echo "✔ IMPORTS RESTORED"
