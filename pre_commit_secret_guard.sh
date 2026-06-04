#!/usr/bin/env bash

echo "[SECURITY] Scanning for secrets..."

if grep -r "PASSWORD\|TOKEN\|SECRET\|KEY=" . --exclude-dir=.git; then
    echo "BLOCKED: Secrets detected"
    exit 1
fi

echo "OK: No secrets detected"
