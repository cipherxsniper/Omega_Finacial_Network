#!/bin/bash

echo "🔱 VERIFYING TREASURY ENFORCEMENT LAYER"

grep -R "INSERT INTO ledger_postings" omega_control_plane_api.py || echo "✔ No direct ledger writes in control plane"
grep -R "transfer_funds(" omega_control_plane_api.py || echo "✔ transfer_funds replaced or routed"

echo "DONE"
