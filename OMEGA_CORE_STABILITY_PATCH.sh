#!/data/data/com.termux/files/usr/bin/bash

set -e

echo "🔱 APPLYING OMEGA CORE STABILITY PATCH (CLEAN FIX)"

# FIX 1: INIT CARD DB FIRST (CRITICAL)
python3 - << 'PY'
from omega_card_registry import init_cards
init_cards()
print("[OK] cards table initialized")
PY

# FIX 2: FIX PSYCOPG2 DSN (REAL FIX)
export DB_NAME="dbname=omega_bank"

# FIX 3: FORCE CLEAN PYTHON CACHE
find . -name "__pycache__" -type d -exec rm -rf {} +

# FIX 4: VERIFY IMPORT CHAIN
python3 - << 'PY'
from omega_card_acquiring_engine import issue_card
print("[OK] card engine import stable")
PY

echo "🔱 OMEGA CORE STABILITY PATCH COMPLETE"
