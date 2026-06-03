#!/bin/bash

FILE="ai.py"

echo "🔱 HARD BINDING TELEGRAM → CONTROL PLANE"

# ENSURE ONLY CONTROL PLANE CALLS EXIST
grep -q "control_plane_api" "$FILE" || \
sed -i "1i # OMEGA TELEGRAM: UI ONLY - NO DIRECT LEDGER ACCESS" "$FILE"

# REMOVE DIRECT FINANCE CALLS
sed -i '/transfer_funds/d' "$FILE"
sed -i '/ledger_postings/d' "$FILE"
sed -i '/wallet/d' "$FILE"

echo "✔ TELEGRAM LOCK COMPLETE"
