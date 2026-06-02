import os
import time
import shutil
from pathlib import Path

ENV = Path("~/Omega-Production/omega_bank/.env").expanduser()
BACKUP = ENV.with_suffix(".env.backup")

def backup():
    if ENV.exists() and not BACKUP.exists():
        shutil.copy(ENV, BACKUP)

def restore():
    if not ENV.exists() and BACKUP.exists():
        shutil.copy(BACKUP, ENV)
        print("[OMEGA] .env RESTORED")

def verify():
    if not ENV.exists():
        print("[OMEGA] .env MISSING → restoring")
        restore()

while True:
    backup()
    verify()
    time.sleep(3)
