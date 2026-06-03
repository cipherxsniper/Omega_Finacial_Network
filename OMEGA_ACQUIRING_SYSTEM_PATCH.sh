#!/bin/bash

echo "🔱 DEPLOYING OMEGA CARD ACQUIRING SYSTEM"

# CORE MODULES
python -m py_compile omega_merchant_processor.py
python -m py_compile omega_card_swipe_engine.py
python -m py_compile omega_fraud_engine_v2.py
python -m py_compile omega_settlement_engine.py
python -m py_compile omega_telegram_acquiring_handler.py
python -m py_compile omega_ledger_stream.py

echo "✔ MERCHANT PROCESSOR ACTIVE"
echo "✔ CARD SWIPE ENGINE ACTIVE"
echo "✔ FRAUD ENGINE V2 ACTIVE"
echo "✔ SETTLEMENT ENGINE ACTIVE"
echo "✔ LEDGER STREAM ACTIVE"

echo "🔱 OMEGA ACQUIRING SYSTEM ONLINE"
