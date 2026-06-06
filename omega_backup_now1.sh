#!/bin/bash
# OMEGA BACKUP — Run from inside omega_bank
# cd ~/Omega-Production/omega_bank && bash omega_backup_now.sh

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
HOME_DIR="$HOME"
BANK_DIR="${HOME_DIR}/Omega-Production/omega_bank"
BACKUP_DIR="${HOME_DIR}/Omega-Production/backups"
ZIP_PATH="${BACKUP_DIR}/omega_live_checkpoint_${TIMESTAMP}.zip"

echo ""
echo "============================================================"
echo "  OMEGA BACKUP"
echo "============================================================"
echo "  Bank dir:  ${BANK_DIR}"
echo "  Backup to: ${ZIP_PATH}"
echo ""

mkdir -p "$BACKUP_DIR"

cd "$BANK_DIR"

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
echo "  Zip done: ${ZIP_PATH}"
echo "  Size:     ${SIZE}"
echo ""

# Git commit
git -C "$BANK_DIR" add -A 2>/dev/null || true
git -C "$BANK_DIR" commit -m "CHECKPOINT [${TIMESTAMP}] — 55 live files frozen" \
  --allow-empty 2>/dev/null \
  && echo "  Git commit: SUCCESS" \
  || echo "  Git: skipped (no repo or nothing new)"

echo ""
echo "============================================================"
echo "  DONE. Zip saved to ~/Omega-Production/backups/"
echo "  Upload that zip to Google Drive to be safe."
echo "============================================================"
echo ""
