#!/data/data/com.termux/files/usr/bin/bash

echo "🔱 RESTARTING OMEGA CORE CLEANLY"

pkill -f ai.py
pkill -f omega_event_bus
pkill -f omega_ledger_post

sleep 1

python3 ai.py
