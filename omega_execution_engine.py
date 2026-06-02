import os
import subprocess
import time
import json
from datetime import datetime

REPO = os.path.expanduser("~/Omega-Production")

PATCH_DIR = os.path.join(REPO, ".omega_patches")
LOG_FILE = os.path.join(REPO, "omega_exec.log")

os.makedirs(PATCH_DIR, exist_ok=True)

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] {msg}\n")

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def apply_patch(patch_file):
    log(f"Applying patch: {patch_file}")

    result = run(f"git apply {patch_file}")

    if result.returncode != 0:
        log("PATCH FAILED")
        return False

    return True

def run_tests():
    # extend later (pytest / ledger validation)
    result = run("python -m py_compile $(find . -name '*.py')")
    return result.returncode == 0

def commit_and_push(message):
    run("git add .")
    run(f'git commit -m "{message}"')
    run("git push")

def execute_patch_cycle():
    patches = [f for f in os.listdir(PATCH_DIR) if f.endswith(".patch")]

    for patch in patches:
        patch_path = os.path.join(PATCH_DIR, patch)

        if not apply_patch(patch_path):
            log("ABORT PATCH CYCLE")
            continue

        if not run_tests():
            log("TEST FAILED → ROLLBACK REQUIRED")
            run("git reset --hard")
            continue

        commit_and_push(f"Omega auto-patch: {patch}")

        os.remove(patch_path)
        log(f"PATCH APPLIED SUCCESSFULLY: {patch}")

if __name__ == "__main__":
    log("Omega Execution Engine ONLINE")

    while True:
        execute_patch_cycle()
        time.sleep(15)
