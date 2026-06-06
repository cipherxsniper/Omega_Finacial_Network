#!/data/data/com.termux/files/usr/bin/bash

set -e

BASE_DIR="$HOME/Omega-Production/omega_bank"
cd "$BASE_DIR" || exit 1

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUT_FILE="omega_snapshot_${TIMESTAMP}.txt"

{
  echo "OMEGA BANK SNAPSHOT"
  echo "===================="
  echo "Timestamp: $(date)"
  echo "Path: $BASE_DIR"
  echo ""
  echo "DIRECTORY TREE"
  echo "--------------"
  find . -maxdepth 4 -type d | sort
  echo ""
  echo "FILE LIST (FULL)"
  echo "----------------"
  find . -type f | sort
  echo ""
  echo "TOP LEVEL OVERVIEW"
  echo "------------------"
  ls -la
} > "$OUT_FILE"

echo "[OK] Snapshot saved to: $BASE_DIR/$OUT_FILE"
