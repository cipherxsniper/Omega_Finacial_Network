import subprocess
import time
from datetime import datetime

LOG = "omega_git_loop.log"

def run(cmd):
    return subprocess.run(cmd, shell=True)

def log(msg):
    with open(LOG, "a") as f:
        f.write(f"[{datetime.now()}] {msg}\n")

def sync():
    run("git add .")
    run(f'git commit -m "Omega sync {datetime.now()}"')
    run("git push")

if __name__ == "__main__":
    log("Git loop started")

    while True:
        sync()
        time.sleep(300)  # every 5 minutes
