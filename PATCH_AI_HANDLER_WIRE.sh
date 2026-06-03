#!/bin/bash

sed -i "s/from omega_telegram_commands import .*/from omega_telegram_handlers_live import balance, transfer, history, card, buy/g" ai.py

echo "✔ HANDLERS WIRED TO LIVE ENGINE"
