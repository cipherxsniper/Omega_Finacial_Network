#!/bin/bash

FILE="omega_control_plane_api.py"

echo "🔱 PATCHING CONTROL PLANE → TREASURY ONLY ROUTE"

# FORCE SPEND GATE IMPORT
grep -q "spend_treasury" "$FILE" || \
sed -i "1i from omega_spend_gate import spend_treasury" "$FILE"

# REMOVE DIRECT LEDGER WRITE PATTERNS
sed -i '/ledger_postings/d' "$FILE"
sed -i '/transfer_funds/d' "$FILE"
sed -i '/wallet_debit/d' "$FILE"

echo "✔ CONTROL PLANE LOCKED TO TREASURY GATE"
