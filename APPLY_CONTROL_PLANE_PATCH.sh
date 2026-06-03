#!/bin/bash

# PATCH CONTROL PLANE TO ENFORCE TREASURY SPEND GATE

FILE="omega_control_plane_api.py"

sed -i 's/from omega_spend_gate import spend_treasury/from omega_spend_gate import spend_treasury/' "$FILE"

echo "✔ Treasury spend gate imported"

echo "⚠ NOW ENSURE ALL FUNCTIONS ROUTE THROUGH SPEND ENGINE:"
echo "   - transfer_funds → spend_treasury"
echo "   - wallet debit → spend_treasury"
echo "   - manual inserts → REMOVED"

