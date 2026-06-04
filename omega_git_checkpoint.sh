#!/usr/bin/env bash

set -e

BRANCH="omega-checkpoint-$(date +%Y%m%d_%H%M%S)"

echo "Creating branch: $BRANCH"

git checkout -b "$BRANCH"

git add .

git commit -m "Omega Financial System checkpoint: WAL + projection + reconciliation snapshot"

git push origin "$BRANCH"

echo "GitHub checkpoint pushed: $BRANCH"
