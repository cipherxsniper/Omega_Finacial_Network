#!/bin/bash

set -e

echo "🔱 OMEGA FULL FINTECH STACK STARTING..."

export OMEGA_ENV=production
export PYTHONUNBUFFERED=1

# -----------------------------
# 1. START DATABASE CHECK
# -----------------------------
echo "✔ Checking PostgreSQL..."
psql omega_bank -c "SELECT 1;" > /dev/null

# -----------------------------
# 2. START CORE ENGINE
# -----------------------------
echo "✔ Starting Treasury Core..."

python3 omega_control_plane_api.py &
CONTROL_PLANE_PID=$!

# -----------------------------
# 3. START TELEGRAM BOT
# -----------------------------
echo "✔ Starting Telegram Bot..."

python3 ai.py &
BOT_PID=$!

# -----------------------------
# 4. START LEDGER STREAM ENGINE
# -----------------------------
echo "✔ Starting Ledger Stream..."

python3 omega_ledger_stream.py &
STREAM_PID=$!

# -----------------------------
# 5. START MERCHANT SIMULATOR
# -----------------------------
echo "✔ Starting Merchant Engine..."

python3 omega_merchant_processor.py &
MERCHANT_PID=$!

# -----------------------------
# 6. START FRAUD ENGINE
# -----------------------------
echo "✔ Starting Fraud Engine..."

python3 omega_fraud_engine.py &
FRAUD_PID=$!

# -----------------------------
# 7. START CARD ACQUIRING ENGINE
# -----------------------------
echo "✔ Starting Card Acquiring System..."

python3 omega_card_acquiring_engine.py &
CARD_PID=$!

# -----------------------------
# FINAL STATE
# -----------------------------
echo "🔱 ALL SYSTEMS ONLINE"
echo "CONTROL PLANE PID: $CONTROL_PLANE_PID"
echo "BOT PID: $BOT_PID"
echo "STREAM PID: $STREAM_PID"
echo "MERCHANT PID: $MERCHANT_PID"
echo "FRAUD PID: $FRAUD_PID"
echo "CARD PID: $CARD_PID"

wait
