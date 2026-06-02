#!/usr/bin/env python3

import os
import subprocess

ROOT = os.getcwd()

PATTERNS = [
    "OMEGA PSQL MODE",
    "LEDGER SNAPSHOT",
    "ORDER BY created_at DESC",
    "OMEGA BALANCES",
    "print(rows)",
    "fetchall()",
]

print("\n===== OMEGA BANK FORENSICS =====\n")

try:
    bank_path = subprocess.check_output(
        ["which", "bank"],
        text=True
    ).strip()

    print(f"[BANK EXECUTABLE]")
    print(bank_path)

except Exception as e:
    print(f"[ERROR locating bank] {e}")
    bank_path = None

if bank_path and os.path.exists(bank_path):

    print("\n[BANK FILE INFO]")
    print(os.path.realpath(bank_path))

    try:
        with open(bank_path, "r", errors="ignore") as f:
            data = f.read(5000)

        print("\n[FIRST 5KB OF BANK EXECUTABLE]")
        print("=" * 60)
        print(data[:5000])
        print("=" * 60)

    except Exception as e:
        print(f"Unable to read bank executable: {e}")

print("\n[SEARCHING REPO]\n")

for pattern in PATTERNS:

    print(f"\n--- {pattern} ---")

    try:

        result = subprocess.run(
            [
                "grep",
                "-R",
                "-n",
                "--binary-files=without-match",
                pattern,
                ROOT
            ],
            capture_output=True,
            text=True
        )

        output = result.stdout.strip()

        if output:
            print(output[:15000])
        else:
            print("NOT FOUND")

    except Exception as e:
        print(e)

print("\n===== DONE =====")
