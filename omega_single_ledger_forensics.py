#!/usr/bin/env python3

import os
import subprocess
import json
from datetime import datetime

ROOT = os.getcwd()

PATTERNS = [
    "OMEGA PSQL MODE",
    "LEDGER SNAPSHOT",
    "NULLS LAST",
    "ORDER BY created_at DESC",
    "ledger_events",
    "wallet_id",
]

def run(cmd):
    try:
        return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)
    except Exception as e:
        return str(e)

def ps_scan():
    print("\n🧠 ACTIVE OMEGA PROCESSES\n")
    out = run(["ps", "-ef"])
    for line in out.splitlines():
        if any(k in line.lower() for k in ["omega", "python", "postgres"]):
            print(line)

def ledger_scan():
    print("\n💰 LEDGER ANOMALY CHECK\n")
    try:
        out = run(["python3", "bank", "balances"])
        print(out)
    except Exception as e:
        print(e)

def repo_scan():
    print("\n🔍 REPO FORENSICS\n")
    for p in PATTERNS:
        print(f"\n--- {p} ---")
        out = run(["grep", "-R", "-n", "--binary-files=without-match", p, ROOT])
        print(out[:3000] if out else "NOT FOUND")

def log_scan():
    print("\n📒 LOG DRIFT SCAN\n")
    logs = ["omega_ceo.log", "async_kernel.log", "event_server.log"]
    for l in logs:
        if os.path.exists(l):
            tail = run(["tail", "-n", "20", l])
            print(f"\n[{l}]\n{tail}")

def anomaly_check():
    print("\n🚨 BALANCE ANOMALY DETECTION\n")
    out = run(["python3", "bank", "balances"])

    negative = []
    for line in out.splitlines():
        if "-" in line and "Decimal" in line:
            negative.append(line)

    if negative:
        print("❌ NEGATIVE BALANCES DETECTED:")
        for n in negative:
            print(n)
    else:
        print("✔ NO NEGATIVE BALANCE ANOMALY")

def main():
    print("\n══════════════════════════════")
    print("🏦 OMEGA SINGLE LEDGER FORENSICS")
    print("TIME:", datetime.utcnow().isoformat())
    print("══════════════════════════════")

    ps_scan()
    ledger_scan()
    repo_scan()
    log_scan()
    anomaly_check()

    print("\n══════════════════════════════")
    print("✔ FORENSICS COMPLETE")
    print("══════════════════════════════\n")

if __name__ == "__main__":
    main()
