#!/usr/bin/env python3
"""
OMEGA FREEZE — Chaos to Clarity
================================
Moves all orphaned files to _archive/.
Touches NOTHING in the live set.
100% reversible. Zero deletions.

Run with:
  PYTHONPATH="" python3 omega_freeze.py

Then to undo everything:
  PYTHONPATH="" python3 omega_freeze.py --undo
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime

# ── Detect directories ────────────────────────────────────────────────────────
_here = Path(".").resolve()
if _here.name == "omega_bank":
    SCAN_DIR = _here
else:
    SCAN_DIR = _here / "omega_bank"
    if not SCAN_DIR.exists():
        SCAN_DIR = _here

ARCHIVE_DIR = SCAN_DIR / "_archive"
MANIFEST_PATH = SCAN_DIR / "_FREEZE_MANIFEST.txt"
REPORT_PATH = SCAN_DIR / "omega_scan_report.json"

UNDO_MODE = "--undo" in sys.argv

# ── Safety: require the scan report ──────────────────────────────────────────
if not REPORT_PATH.exists():
    print("")
    print("  ERROR: omega_scan_report.json not found.")
    print("  Run omega_scanner.py first, then run this script.")
    print("")
    sys.exit(1)

# ── Load the scan report ──────────────────────────────────────────────────────
report = json.loads(REPORT_PATH.read_text())
all_records = report["files"]

live_names = set(r["name"] for r in all_records if r["is_live"])
dead_names  = set(r["name"] for r in all_records if not r["is_live"])

# Always protect these no matter what
ALWAYS_KEEP = set([
    "omega_scan_report.json",
    "SYSTEM_MAP.md",
    "_FREEZE_MANIFEST.txt",
    "omega_freeze.py",
    "omega_scanner.py",
    "requirements.txt",
    ".env",
    ".gitignore",
    "README.md",
])

# ── UNDO MODE ─────────────────────────────────────────────────────────────────
if UNDO_MODE:
    print("")
    print("=" * 60)
    print("  OMEGA FREEZE — UNDO MODE")
    print("=" * 60)
    print("")

    if not ARCHIVE_DIR.exists():
        print("  Nothing to undo. _archive/ does not exist.")
        sys.exit(0)

    moved_back = 0
    failed = []

    for f in sorted(ARCHIVE_DIR.iterdir()):
        if f.is_file():
            dest = SCAN_DIR / f.name
            if dest.exists():
                print("  SKIP (already exists): " + f.name)
                continue
            try:
                shutil.move(str(f), str(dest))
                moved_back += 1
                print("  RESTORED: " + f.name)
            except Exception as e:
                failed.append(f.name + " (" + str(e) + ")")

    print("")
    print("  Restored: " + str(moved_back) + " files")
    if failed:
        print("  Failed:   " + str(len(failed)))
        for f in failed:
            print("    - " + f)
    print("")
    print("  Undo complete. _archive/ still exists but is now mostly empty.")
    print("=" * 60)
    sys.exit(0)

# ── FREEZE MODE ───────────────────────────────────────────────────────────────
print("")
print("=" * 60)
print("  OMEGA FREEZE — CHAOS TO CLARITY")
print("=" * 60)
print("")
print("  Scan dir:   " + str(SCAN_DIR))
print("  Archive to: " + str(ARCHIVE_DIR))
print("  Live files: " + str(len(live_names)))
print("  To archive: " + str(len(dead_names)))
print("")
print("  IMPORTANT: Nothing will be deleted.")
print("  Run with --undo at any time to reverse this.")
print("")

# Confirm
response = input("  Type YES to proceed: ").strip()
if response != "YES":
    print("")
    print("  Aborted. Nothing was changed.")
    sys.exit(0)

print("")

# Create archive dir
ARCHIVE_DIR.mkdir(exist_ok=True)

# Track results
archived = []
skipped_live = []
skipped_missing = []
failed = []
already_there = []

# ── Move dead files ───────────────────────────────────────────────────────────
for record in sorted(all_records, key=lambda r: r["name"]):
    name = record["name"]
    src = SCAN_DIR / name

    # Never move live files
    if record["is_live"]:
        skipped_live.append(name)
        continue

    # Never move protected files
    if name in ALWAYS_KEEP:
        skipped_live.append(name)
        continue

    # Skip if not actually present (already moved or never existed)
    if not src.exists():
        skipped_missing.append(name)
        continue

    dest = ARCHIVE_DIR / name

    # If something with same name already in archive, rename with suffix
    if dest.exists():
        dest = ARCHIVE_DIR / (name + ".dup")

    try:
        shutil.move(str(src), str(dest))
        archived.append(name)
        print("  ARCHIVED: " + name)
    except Exception as e:
        failed.append(name + " (" + str(e) + ")")
        print("  FAILED:   " + name + " -- " + str(e))

# ── Write manifest ────────────────────────────────────────────────────────────
now = datetime.now().isoformat()
manifest_lines = []
manifest_lines.append("OMEGA FREEZE MANIFEST")
manifest_lines.append("Generated: " + now)
manifest_lines.append("=" * 60)
manifest_lines.append("")
manifest_lines.append("LIVE FILES PROTECTED (" + str(len(skipped_live)) + ")")
manifest_lines.append("-" * 40)
for n in sorted(skipped_live):
    manifest_lines.append("  LIVE: " + n)
manifest_lines.append("")
manifest_lines.append("FILES ARCHIVED (" + str(len(archived)) + ")")
manifest_lines.append("-" * 40)
for n in sorted(archived):
    manifest_lines.append("  ARCHIVED: " + n)
manifest_lines.append("")
if failed:
    manifest_lines.append("FAILED TO MOVE (" + str(len(failed)) + ")")
    manifest_lines.append("-" * 40)
    for n in failed:
        manifest_lines.append("  FAILED: " + n)
    manifest_lines.append("")
manifest_lines.append("TO UNDO: PYTHONPATH='' python3 omega_freeze.py --undo")

MANIFEST_PATH.write_text("\n".join(manifest_lines))

# ── Final summary ─────────────────────────────────────────────────────────────
print("")
print("=" * 60)
print("  FREEZE COMPLETE")
print("=" * 60)
print("  Archived:        " + str(len(archived)) + " files -> _archive/")
print("  Live (kept):     " + str(len(skipped_live)) + " files")
print("  Failed:          " + str(len(failed)) + " files")
print("")
print("  Manifest saved:  _FREEZE_MANIFEST.txt")
print("")
print("  Your clean workspace now contains only live files.")
print("")
print("  To UNDO everything:")
print("    PYTHONPATH='' python3 omega_freeze.py --undo")
print("=" * 60)
print("")
