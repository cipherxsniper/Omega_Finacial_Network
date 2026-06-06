#!/usr/bin/env bash
set -e

# =========================
# CONFIG
# =========================
SOURCE_DIR="$HOME/Omega-Production/omega_bot"
EXPORT_NAME="Omega Financial Network"
ZIP_NAME="Omega_Financial_Network.zip"

WORKDIR="$HOME"
EXPORT_DIR="$WORKDIR/$EXPORT_NAME"
ZIP_PATH="$WORKDIR/$ZIP_NAME"

DOWNLOAD_DIR="$HOME/storage/downloads"
REPO_URL="https://github.com/cipherxsniper/Omega_Finacial_Network.git"
BRANCH="main"

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"

# =========================
# VALIDATION
# =========================
if [ ! -d "$SOURCE_DIR" ]; then
  echo "[ERROR] Source directory not found: $SOURCE_DIR"
  exit 1
fi

echo "[+] Source found: $SOURCE_DIR"

# =========================
# CLEAN + CREATE EXPORT FOLDER
# =========================
rm -rf "$EXPORT_DIR"
mkdir -p "$EXPORT_DIR"

echo "[+] Copying project into export folder..."

rsync -av \
  --exclude ".git" \
  --exclude "__pycache__" \
  --exclude "*.pyc" \
  --exclude "*.log" \
  --exclude "node_modules" \
  "$SOURCE_DIR/" "$EXPORT_DIR/"

echo "[+] Project copied to: $EXPORT_DIR"

# =========================
# CREATE ZIP
# =========================
echo "[+] Creating ZIP..."

cd "$WORKDIR"
zip -r "$ZIP_PATH" "$EXPORT_NAME" >/dev/null

echo "[+] ZIP created: $ZIP_PATH"

# =========================
# MOVE TO ANDROID DOWNLOADS
# =========================
mkdir -p "$DOWNLOAD_DIR"
cp "$ZIP_PATH" "$DOWNLOAD_DIR/"

ANDROID_ZIP="$DOWNLOAD_DIR/$ZIP_NAME"

echo "[+] Moved to Downloads: $ANDROID_ZIP"

# =========================
# OPEN FILE MANAGER (ANDROID)
# =========================
echo "[+] Opening file manager..."

am start \
  -a android.intent.action.VIEW \
  -d "file://$ANDROID_ZIP" >/dev/null 2>&1 || true

# =========================
# GIT PUSH
# =========================
echo "[+] Preparing Git repository..."

cd "$EXPORT_DIR"

if [ ! -d ".git" ]; then
  git init
  git branch -M "$BRANCH"
  git remote add origin "$REPO_URL"
fi

git add .

git commit -m "Omega Financial Network snapshot $TIMESTAMP" || echo "[!] No changes to commit"

git remote set-url origin "$REPO_URL" || true

echo "[+] Pushing to GitHub..."

git push -u origin "$BRANCH" || git push origin "$BRANCH"

echo "[✓] DONE: Exported, zipped, opened, and pushed."
