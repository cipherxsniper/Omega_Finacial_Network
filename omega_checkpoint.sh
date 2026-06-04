#!/usr/bin/env bash

set -e

MSG=${1:-"OMEGA CHECKPOINT"}

echo "=================================="
echo "OMEGA CHECKPOINT DEPLOYMENT"
echo "=================================="

echo "[1] Running secret scan..."
if grep -R -Ei "(api_key|secret|token|password)" . --exclude-dir=.git; then
    echo "❌ SECURITY BLOCK: Secrets detected"
    exit 1
fi

echo "[2] Staging changes..."
git add .

echo "[3] Committing..."
git commit -m "$MSG" || echo "No changes to commit"

echo "[4] Pushing to GitHub..."
git push origin HEAD

echo "=================================="
echo "✅ CHECKPOINT DEPLOYED SUCCESSFULLY"
echo "=================================="
