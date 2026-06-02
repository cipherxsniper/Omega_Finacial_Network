#!/data/data/com.termux/files/usr/bin/bash

ROOT="$HOME/Omega-Production"
OUT="$ROOT/omega_capture_$(date +%s).txt"
ZIP="$ROOT/omega_capture_$(date +%s).zip"

echo "[COPYCD] scanning $ROOT"

find "$ROOT" -type f \
  ! -path "*/.git/*" \
  ! -path "*/__pycache__/*" \
  > "$OUT"

echo "[COPYCD] files written: $OUT"

zip -r "$ZIP" "$ROOT" >/dev/null 2>&1

termux-clipboard-set < "$OUT"

echo "[COPYCD COMPLETE]"
echo "TEXT: $OUT"
echo "ZIP:  $ZIP"
