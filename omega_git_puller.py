import os
import time
import subprocess

REPO = os.path.expanduser("~/Omega-Production")

def run(cmd):
    return subprocess.run(cmd, shell=True, cwd=REPO, capture_output=True, text=True)

def pull():
    print("[OMEGA PULL] syncing GitHub state...")
    run("git pull origin main")

def loop():
    while True:
        try:
            pull()
        except Exception as e:
            print("[ERROR]", e)

        time.sleep(60)  # 1-minute sync cycle

if __name__ == "__main__":
    loop()
