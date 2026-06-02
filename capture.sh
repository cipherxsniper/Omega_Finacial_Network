#!/data/data/com.termux/files/usr/bin/bash

set -e

BASE_DIR="$(pwd)"
TS=$(date +%s)

OUT_FILE="omega_capture_${TS}.txt"
ZIP_FILE="omega_capture_${TS}.zip"
LIST_FILE=".file_list_${TS}.tmp"

echo "[CAPTURE] Scanning: $BASE_DIR"

# Build safe file list (NO /tmp, NO system dependency)
find . -type f \
  ! -path "./.git/*" \
  ! -path "./__pycache__/*" \
  ! -name "*.pyc" \
  ! -name "*.zip" \
  ! -name "omega_capture_*.txt" \
  > "$LIST_FILE"

echo "[CAPTURE] Writing output..."

echo "OMEGA CAPTURE REPORT - $TS" > "$OUT_FILE"
echo "ROOT: $BASE_DIR" >> "$OUT_FILE"
echo "" >> "$OUT_FILE"

while read -r file; do
  echo "====================" >> "$OUT_FILE"
  echo "FILE: $file" >> "$OUT_FILE"
  echo "====================" >> "$OUT_FILE"
  cat "$file" >> "$OUT_FILE" 2>/dev/null || true
  echo -e "\n\n" >> "$OUT_FILE"
done < "$LIST_FILE"

echo "[CAPTURE] Creating ZIP..."
zip -r "$ZIP_FILE" . \
  -x "*.git*" \
  -x "__pycache__/*" \
  -x "*.pyc" \
  -x "omega_capture_*.txt" \
  -x "*.zip"

echo "[CAPTURE] Copying to clipboard..."
termux-clipboard-set < "$OUT_FILE"

rm -f "$LIST_FILE"

echo "[CAPTURE COMPLETE]"
echo "TEXT: $OUT_FILE"
echo "ZIP:  $ZIP_FILE"
