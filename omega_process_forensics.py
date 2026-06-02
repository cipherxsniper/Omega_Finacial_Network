#!/usr/bin/env python3

import psutil

print("\n=== OMEGA PROCESS FORENSICS ===\n")

for p in psutil.process_iter(["pid","cmdline"]):
    try:
        cmd = " ".join(p.info["cmdline"])
    except:
        continue

    if "omega" in cmd.lower():
        print(f"PID={p.pid}")
        print(cmd)
        print("-"*80)
