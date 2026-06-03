#!/bin/bash

echo "🔱 STARTING OMEGA FINTECH STACK..."

export PYTHONUNBUFFERED=1

python3 omega_telegram_router.py &
python3 omega_control_plane_api.py &
python3 omega_ledger.py &
python3 omega_spend_gate.py &
python3 omega_fraud_engine.py &
python3 omega_issuing_client.py &

echo "✔ OMEGA STACK ONLINE"
