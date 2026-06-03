#!/bin/bash

SESSION="omega_fintech"

# kill existing session if exists
tmux kill-session -t $SESSION 2>/dev/null

# create new session (detached)
tmux new-session -d -s $SESSION -n core

# PANEL 1 — TELEGRAM BOT
tmux send-keys -t $SESSION:core "cd ~/Omega-Production/omega_bank && python3 ai.py" C-m

# PANEL 2 — WEBHOOK SERVER
tmux split-window -h -t $SESSION:core
tmux send-keys -t $SESSION:core.1 "cd ~/Omega-Production/omega_bank && python3 run_webhooks.py" C-m

# PANEL 3 — STRIPE LISTENER
tmux split-window -v -t $SESSION:core.1
tmux send-keys -t $SESSION:core.2 "stripe listen --forward-to localhost:5050/webhook/stripe" C-m

# PANEL 4 — DATABASE MONITOR
tmux split-window -v -t $SESSION:core.0
tmux send-keys -t $SESSION:core.3 "cd ~/Omega-Production/omega_bank && psql omega_bank" C-m

tmux select-layout tiled
tmux attach -t $SESSION
