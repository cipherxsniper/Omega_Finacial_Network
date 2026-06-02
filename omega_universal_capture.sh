#!/data/data/com.termux/files/usr/bin/bash

set -e

TS=$(date +%s)

OUT_FILE="omega_full_capture_${TS}.txt"
ZIP_FILE="omega_full_capture_${TS}.zip"
FILE_LIST=".file_list_${TS}.tmp"
DB_DUMP=".pg_dump_${TS}.sql"

BASE_DIRS=(
  "$HOME/Omega-Production"
  "$HOME/Omega-Production/omega_bank"
)

echo "[OMEGA CAPTURE] Starting full system snapshot..."

# -----------------------------
# FILE SYSTEM SCAN
# -----------------------------
echo "[1/3] Scanning filesystem..."

> "$FILE_LIST"

for dir in "${BASE_DIRS[@]}"; do
  if [ -d "$dir" ]; then
    find "$dir" -type f \
      ! -path "*/.git/*" \
      ! -path "*/__pycache__/*" \
      ! -name "*.pyc" \
      ! -name "*.zip" \
      ! -name "omega_full_capture_*.txt" \
      >> "$FILE_LIST"
  fi
done

# -----------------------------
# POSTGRES SNAPSHOT
# -----------------------------
echo "[2/3] Dumping PostgreSQL schema..."

pg_dump -U "$OMEGA_DB_USER" -d "$OMEGA_DB" --schema-only > "$DB_DUMP" 2>/dev/null || {
  echo "[WARN] pg_dump failed or not accessible - skipping DB snapshot"
  echo "DB: SKIPPED" > "$DB_DUMP"
}

# -----------------------------
# BUILD REPORT
# -----------------------------
echo "[3/3] Building unified capture..."

echo "OMEGA FULL SYSTEM CAPTURE - $TS" > "$OUT_FILE"
echo "===================================" >> "$OUT_FILE"
echo "" >> "$OUT_FILE"

echo "=== POSTGRES SCHEMA ===" >> "$OUT_FILE"
cat "$DB_DUMP" >> "$OUT_FILE"
echo -e "\n\n" >> "$OUT_FILE"

echo "=== FILE SYSTEM SNAPSHOT ===" >> "$OUT_FILE"

while read -r file; do
  echo "------------------------" >> "$OUT_FILE"
  echo "FILE: $file" >> "$OUT_FILE"
  echo "------------------------" >> "$OUT_FILE"
  cat "$file" >> "$OUT_FILE" 2>/dev/null || true
  echo -e "\n\n" >> "$OUT_FILE"
done < "$FILE_LIST"

# -----------------------------
# ZIP ARCHIVE
# -----------------------------
echo "[FINAL] Creating ZIP bundle..."

zip -r "$ZIP_FILE" \
  "$OUT_FILE" \
  "$DB_DUMP" \
  -x "*.git*" \
  -x "__pycache__/*" \
  -x "*.pyc" \
  -x "*.zip"

# -----------------------------
# CLEANUP
# -----------------------------
rm -f "$FILE_LIST"

echo "[COMPLETE]"
echo "TEXT: $OUT_FILE"
echo "ZIP:  $ZIP_FILE"
