#!/usr/bin/env bash

set -e

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTDIR="omega_snapshot_$TIMESTAMP"

mkdir -p "$OUTDIR"

echo "[1/3] Exporting omega_ledger..."
pg_dump omega_ledger > "$OUTDIR/omega_ledger.sql"

echo "[2/3] Exporting omega_bank..."
pg_dump omega_bank > "$OUTDIR/omega_bank.sql"

echo "[3/3] Creating integrity manifest..."
find . -maxdepth 1 -type f -exec sha256sum {} \; > "$OUTDIR/manifest.sha256"

echo "Creating ZIP archive..."
zip -r "${OUTDIR}.zip" "$OUTDIR" >/dev/null

echo "DONE: ${OUTDIR}.zip created"
