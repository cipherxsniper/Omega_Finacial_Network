#!/data/data/com.termux/files/usr/bin/bash

cd ~/Omega-Production/omega_bank

termux-wake-lock

while true; do
    echo "[OMEGA PHONE 1] restarting bot..." >> omega_telegram.log
    python omega_telegram.py >> omega_telegram.log 2>&1
    sleep 3
done
