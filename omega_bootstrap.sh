#!/data/data/com.termux/files/usr/bin/bash

set -e

echo "[OMEGA] Installing dependencies..."

pkg update -y
pkg install -y python git zip termux-api postgresql

pip install python-telegram-bot psycopg2-binary python-dotenv

echo "[OMEGA] Creating project structure..."
mkdir -p ~/Omega-Production/omega_bank/.omega_runtime

echo "[OMEGA] Init git repo..."
cd ~/Omega-Production
git init || true

echo "[OMEGA] DONE"
echo "Run: python omega_telegram.py"
