#!/bin/bash

FILE="ai.py"

sed -i 's/unknown/router/g' "$FILE"

echo "✔ HANDLER BIND FIXED"
