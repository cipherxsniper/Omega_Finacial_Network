#!/bin/bash
# OMEGA BACKUP — Run this RIGHT NOW before anything else
# This creates a timestamped zip of your 55 live files only
#
# Run from inside omega_bank:
#   cd /Omega-Production/omega_bank
#   bash omega_backup_now.sh

set -e

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="omega_live_checkpoint_${TIMESTAMP}"
BACKUP_DIR="/Omega-Production/backups"
ZIP_PATH="${BACKUP_DIR}/${BACKUP_NAME}.zip"

echo ""
echo "============================================================"
echo "  OMEGA BACKUP — Live Files Only"
echo "============================================================"
echo "  Timestamp: ${TIMESTAMP}"
echo "  Output:    ${ZIP_PATH}"
echo ""

# Create backup dir
mkdir -p "$BACKUP_DIR"

# Files to include (everything except _archive, __pycache__, logs, snapshots)
zip -r "$ZIP_PATH" . \
  --exclude "*/_archive/*" \
  --exclude "*/__pycache__/*" \
  --exclude "*/logs/*" \
  --exclude "*/runtime/*" \
  --exclude "*/state_store/*" \
  --exclude "*/storage/*" \
  --exclude "*/checkpoints_latest/*" \
  --exclude "*omega_snapshot*" \
  --exclude "*.log" \
  --exclude "*.rdb" \
  -q

SIZE=$(du -sh "$ZIP_PATH" | cut -f1)

echo "  Zip created: ${ZIP_PATH}"
echo "  Size:        ${SIZE}"
echo ""

# Git checkpoint
echo "  Running git checkpoint..."
cd /Omega-Production/omega_bank

git add -A 2>/dev/null || true

git commit -m "CHECKPOINT [${TIMESTAMP}] — 55 live files frozen, 1029 archived" \
  --allow-empty 2>/dev/null && echo "  Git commit: SUCCESS" || echo "  Git: no repo or nothing to commit (that's OK)"

echo ""
echo "============================================================"
echo "  BACKUP COMPLETE"
echo "============================================================"
echo "  Local zip:  ${ZIP_PATH}"
echo ""
echo "  Next steps:"
echo "  1. Upload zip to Google Drive manually"
echo "  2. Push git: git push origin main"
echo "  3. Then come back and we build"
echo "============================================================"
echo ""
