#!/data/data/com.termux/files/usr/bin/bash

set -e

BASE_DIR="$HOME/Omega-Production/omega_bank"
cd "$BASE_DIR" || exit 1

echo "[OMEGA] Verifying git repository..."

if [ ! -d ".git" ]; then
  echo "[ERROR] No git repository found in $BASE_DIR"
  echo "Run: git init && git remote add origin <YOUR_REPO_URL>"
  exit 1
fi

echo "[OMEGA] Checking remote origin..."
if ! git remote get-url origin >/dev/null 2>&1; then
  echo "[ERROR] No remote 'origin' configured."
  echo "Run: git remote add origin <YOUR_REPO_URL>"
  exit 1
fi

BRANCH=$(git rev-parse --abbrev-ref HEAD)

echo "[OMEGA] Current branch: $BRANCH"
echo "[OMEGA] Staging changes..."

git add -A

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
git commit -m "OMEGA BANK SNAPSHOT PUSH $TIMESTAMP" || {
  echo "[OMEGA] Nothing to commit."
  exit 0
}

echo "[OMEGA] Pushing to origin/$BRANCH..."
git push origin "$BRANCH"

echo "[OK] Push complete."
