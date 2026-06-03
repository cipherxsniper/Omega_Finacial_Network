#!/bin/bash

FILE="ai.py"

echo "🔱 HARD-LOCKING TELEGRAM → CONTROL PLANE → TREASURY PIPELINE"

# FORCE ALL TRANSFERS THROUGH CONTROL PLANE ONLY
sed -i 's/from omega_control_plane_api import .*transfer_funds.*/from omega_control_plane_api import transfer_funds/g' "$FILE"

# REMOVE ANY DIRECT SPEND IMPORTS
sed -i '/spend_treasury/d' "$FILE"

# ENFORCE SINGLE ENTRY POINT COMMENT HEADER
sed -i '1i # OMEGA FINTECH HARD GATE: ALL MONEY FLOW MUST PASS CONTROL PLANE ONLY' "$FILE"

echo "✔ TELEGRAM LAYER LOCKED"
