import os
import time
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime

ROOTS = [
    os.path.expanduser("~/Omega-Production"),
]

STATE_FILE = os.path.expanduser("~/Omega-Production/.omega_state.db")
LOG_FILE = os.path.expanduser("~/Omega-Production/omega_trigger.log")

IGNORE = {".git", "__pycache__", ".pyc", ".tmp", ".lock"}

# -----------------------------
# FILE HASH
# -----------------------------
def hash_file(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except:
        return None


# -----------------------------
# SCAN FILESYSTEM
# -----------------------------
def scan_files():
    state = {}
    for root in ROOTS:
        for p in Path(root).rglob("*"):
            if not p.is_file():
                continue
            if any(i in str(p) for i in IGNORE):
                continue

            h = hash_file(p)
            if h:
                state[str(p)] = h
    return state


# -----------------------------
# LOAD / SAVE STATE
# -----------------------------
def load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    out = {}
    with open(STATE_FILE, "r") as f:
        for line in f:
            if "|" in line:
                k, v = line.strip().split("|", 1)
                out[k] = v
    return out


def save_state(state):
    with open(STATE_FILE, "w") as f:
        for k, v in state.items():
            f.write(f"{k}|{v}\n")


# -----------------------------
# DIFF ENGINE
# -----------------------------
def diff(old, new):
    events = []

    for k, v in new.items():
        if k not in old:
            events.append(("NEW_FILE", k))
        elif old[k] != v:
            events.append(("MODIFIED", k))

    for k in old:
        if k not in new:
            events.append(("DELETED", k))

    return events


# -----------------------------
# SAAS CLASSIFIER
# -----------------------------
def classify_event(event_type, path):
    path_lower = path.lower()

    if path_lower.endswith(".py"):
        return "PYTHON_CHANGE"

    if "omega_bank" in path_lower:
        return "BANK_CORE_CHANGE"

    if "ledger" in path_lower:
        return "LEDGER_CHANGE"

    if ".sql" in path_lower:
        return "DATABASE_CHANGE"

    return "GENERIC_CHANGE"


# -----------------------------
# ACTION ENGINE
# -----------------------------
def process_event(event_type, path):
    tag = classify_event(event_type, path)

    log(f"{event_type} | {tag} | {path}")

    # --- SaaS TRIGGER RULES ---
    if tag in ["PYTHON_CHANGE", "BANK_CORE_CHANGE"]:
        git_sync()

    if tag == "DATABASE_CHANGE":
        git_sync()

    if event_type == "NEW_FILE":
        git_sync()

    # Future: SaaS packaging trigger hook
    if tag == "PYTHON_CHANGE":
        trigger_saas_builder(path)


# -----------------------------
# GIT SYNC
# -----------------------------
def git_sync():
    try:
        subprocess.run(["git", "add", "-A"], cwd=os.path.expanduser("~/Omega-Production"))
        subprocess.run(["git", "commit", "-m", f"auto-sync {datetime.utcnow()}"], cwd=os.path.expanduser("~/Omega-Production"))
        subprocess.run(["git", "push"], cwd=os.path.expanduser("~/Omega-Production"))
    except Exception as e:
        log(f"GIT ERROR: {e}")


# -----------------------------
# SAAS BUILDER TRIGGER (PLACEHOLDER HOOK)
# -----------------------------
def trigger_saas_builder(path):
    log(f"SAAS_TRIGGER: {path}")
    # future: package module → API → deployable service


# -----------------------------
# LOGGING
# -----------------------------
def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.utcnow()}] {msg}\n")


# -----------------------------
# MAIN LOOP (NOHUP SAFE)
# -----------------------------
def run():
    print("[OMEGA SAAS ENGINE] ACTIVE")

    last_state = load_state()

    while True:
        try:
            new_state = scan_files()
            events = diff(last_state, new_state)

            if events:
                for e in events:
                    process_event(e[0], e[1])

                save_state(new_state)
                last_state = new_state

        except Exception as e:
            log(f"LOOP_ERROR: {e}")

        time.sleep(300)  # 5 minutes


if __name__ == "__main__":
    run()
