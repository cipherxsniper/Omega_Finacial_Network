import os
import time
import hashlib
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(".env_1")

ROOTS = os.getenv("OMEGA_ROOTS", "").split(":")

STATE_FILE = os.getenv("OMEGA_STATE", ".omega_state.txt")
LOG_FILE = os.getenv("OMEGA_LOG", "omega_builder_log.txt")
SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL", "10"))

IGNORE = {".git", "__pycache__", ".zip", ".pyc", ".png", ".jpg", ".mp4"}

def hash_file(path):
    try:
        return hashlib.sha256(open(path,'rb').read()).hexdigest()
    except:
        return None

def scan():
    files = {}

    for root in ROOTS:
        if not root or not os.path.exists(root):
            continue

        for p in Path(root).rglob("*"):
            if not p.is_file():
                continue

            if any(i in str(p) for i in IGNORE):
                continue

            h = hash_file(p)
            if h:
                files[str(p)] = h

    return files

def load_state():
    if not os.path.exists(STATE_FILE):
        return {}

    state = {}
    with open(STATE_FILE, "r") as f:
        for line in f:
            if "|" in line:
                k,v = line.strip().split("|",1)
                state[k] = v
    return state

def save_state(state):
    with open(STATE_FILE, "w") as f:
        for k,v in state.items():
            f.write(f"{k}|{v}\n")

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(msg + "\n")

def diff(old, new):
    changes = []

    for k,v in new.items():
        if k not in old:
            changes.append(("NEW", k))
        elif old[k] != v:
            changes.append(("MODIFIED", k))

    return changes

def build_tasks(changes):
    tasks = []

    for t, file in changes:
        if file.endswith(".py"):
            tasks.append(f"Python change detected → review: {file}")
        elif file.endswith(".sql"):
            tasks.append(f"DB schema change → validate: {file}")
        elif file.endswith(".env"):
            tasks.append(f"Config change → security review: {file}")
        else:
            tasks.append(f"File change → inspect: {file}")

    return tasks

def run_loop():
    print("[OMEGA GLOBAL BRAIN] Multi-root watcher ONLINE")

    while True:
        old = load_state()
        new = scan()

        changes = diff(old, new)

        if changes:
            tasks = build_tasks(changes)

            log("\n=== CYCLE ===")

            for t, f in changes:
                log(f"{t}: {f}")

            for task in tasks:
                log(f"TASK: {task}")
                print("[TASK]", task)

            save_state(new)

        time.sleep(SCAN_INTERVAL)

if __name__ == "__main__":
    run_loop()
