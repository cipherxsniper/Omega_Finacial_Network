#!/usr/bin/env python3
"""
OMEGA CODEBASE ARCHAEOLOGIST
=============================
Run this from inside your omega_bank directory:
  cd /Omega-Production/omega_bank
  python3 omega_scanner.py

It will produce:
  - omega_scan_report.json  (machine-readable full report)
  - SYSTEM_MAP.md           (human-readable architecture map)

No files are modified. Read-only scan.
"""

import os
import re
import json
import ast
import hashlib
import subprocess
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
SCAN_DIR = Path(".").resolve()
ARCHIVE_PATTERNS = [
    r"\.bak$", r"_BROKEN_BACKUP", r"_backup\.", r"_backup$",
    r"\.broken_backup", r"_bak\d*\.", r"copycd",
]
PATCH_PATTERNS = [r"^patch_", r"^PATCH_", r"^fix_", r"^FIX_"]
ENTRY_POINTS_SH = [
    "OMEGA_RUN_FULL_STACK.sh", "RUN_OMEGA_STACK.sh", "start_stack.sh",
    "start.sh", "start_all.sh", "omega_bootstrap.sh", "OMEGA_RUN_CORE.sh",
    "run_omega_final.sh", "start_omega_stack.sh",
]
ENTRY_POINTS_PY = [
    "main.py", "app.py", "start.py", "omega_kernel.py", "omega_core.py",
    "omega_bank_core.py", "omega_bank_live.py", "bank_live.py",
    "omega_bootstrap.py", "omega_run_core.py",
]
IGNORE_DIRS = {
    "__pycache__", ".git", "node_modules", ".venv", "venv",
    "omega_queues", "state_store", "storage", "logs", "runtime",
    "checkpoints_latest", "ci", "scripts", "security", "terminal_ui",
    "bots", "workers", "models", "api", "adapters", "connectors",
    "integrations", "infrastructure", "database", "core",
]

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def file_hash(path):
    try:
        h = hashlib.md5()
        h.update(path.read_bytes())
        return h.hexdigest()
    except Exception:
        return None

def get_imports(path):
    """Extract all import targets from a Python file."""
    imports = set()
    try:
        source = path.read_text(errors="replace")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.add(node.module.split(".")[0])
    except Exception:
        pass
    return imports

def get_sh_references(path):
    """Extract python script references from a shell script."""
    refs = set()
    try:
        text = path.read_text(errors="replace")
        # python3 somefile.py or python somefile.py
        for m in re.finditer(r'python3?\s+([\w/._-]+\.py)', text):
            refs.add(Path(m.group(1)).stem)
        # source or . another sh
        for m in re.finditer(r'(?:source|\.\s+)([\w/._-]+\.sh)', text):
            refs.add(Path(m.group(1)).stem)
    except Exception:
        pass
    return refs

def classify_file(name):
    """Return a category label for a file."""
    n = name.lower()
    for p in ARCHIVE_PATTERNS:
        if re.search(p, n, re.IGNORECASE):
            return "archive/backup"
    for p in PATCH_PATTERNS:
        if re.search(p, name):
            return "patch/fix"
    if re.search(r'_v\d+', n):
        return "versioned"
    if n.endswith(".log"):
        return "log"
    if n.endswith(".sql"):
        return "sql"
    if n.endswith(".sh"):
        return "shell"
    if n.endswith(".json"):
        return "data/config"
    if n.endswith(".md"):
        return "docs"
    if n.endswith(".py"):
        return "python"
    if n.endswith((".db", ".rdb")):
        return "database"
    return "other"

def guess_domain(name):
    """Guess the functional domain of a file by its name."""
    n = name.lower()
    domains = {
        "ledger":        ["ledger", "posting", "entry", "double_entry"],
        "settlement":    ["settlement", "clearing", "capture"],
        "reconciliation":["reconcil", "drift", "diverge"],
        "authorization": ["auth", "authorization", "spend_gate", "fraud"],
        "card":          ["card", "virtual_card", "card_engine", "issuer", "acquiring"],
        "wallet":        ["wallet", "balance"],
        "treasury":      ["treasury", "capital", "reserve"],
        "stripe":        ["stripe", "webhook", "subscription", "billing"],
        "telegram":      ["telegram", "bot", "command_router"],
        "ai":            ["ai_", "_ai", "ai.py", "ai_brain", "openrouter"],
        "kafka/events":  ["event_bus", "event_queue", "event_server", "stream"],
        "database":      ["db.py", "omega_db", "sqlite", "psql", "postgres"],
        "bootstrap":     ["bootstrap", "genesis", "init_", "seed_"],
        "test/chaos":    ["test", "chaos", "harness", "stress", "sim"],
        "infra/ops":     ["start_", "run_", "stop_", "deploy", "nohup", "ngrok"],
    }
    for domain, keywords in domains.items():
        if any(k in n for k in keywords):
            return domain
    return "misc"

# ─────────────────────────────────────────────
# SCAN
# ─────────────────────────────────────────────

def scan():
    print(f"\n🔍 Scanning: {SCAN_DIR}\n")

    all_files = []
    py_files = []
    sh_files = []

    for p in sorted(SCAN_DIR.iterdir()):
        if p.is_dir() and p.name in IGNORE_DIRS:
            continue
        if p.is_file():
            all_files.append(p)
            if p.suffix == ".py":
                py_files.append(p)
            elif p.suffix == ".sh":
                sh_files.append(p)

    print(f"  Found {len(all_files)} root-level files ({len(py_files)} Python, {len(sh_files)} shell)\n")

    # ── Build import graph ──────────────────────────────────────────────
    print("  Building import graph...")
    import_graph = {}  # stem -> set of stems it imports
    py_stems = {p.stem for p in py_files}

    for p in py_files:
        raw_imports = get_imports(p)
        local_imports = raw_imports & py_stems
        import_graph[p.stem] = local_imports

    # ── Find who is imported by whom ────────────────────────────────────
    imported_by = defaultdict(set)
    for stem, deps in import_graph.items():
        for dep in deps:
            imported_by[dep].add(stem)

    # ── Identify entry points ───────────────────────────────────────────
    print("  Detecting entry points...")
    live_entry_sh = []
    live_entry_py = []

    for name in ENTRY_POINTS_SH:
        p = SCAN_DIR / name
        if p.exists():
            live_entry_sh.append(name)

    for name in ENTRY_POINTS_PY:
        p = SCAN_DIR / name
        if p.exists():
            live_entry_py.append(name)

    # ── BFS from entry points to find live files ─────────────────────────
    print("  Tracing live dependency tree...")
    live_set = set()

    # Seed from shell entry points
    for sh_name in live_entry_sh:
        sh_path = SCAN_DIR / sh_name
        refs = get_sh_references(sh_path)
        live_set.update(refs)

    # Seed from python entry points
    for py_name in live_entry_py:
        live_set.add(Path(py_name).stem)

    # BFS
    queue = list(live_set)
    visited = set(queue)
    while queue:
        stem = queue.pop(0)
        deps = import_graph.get(stem, set())
        for dep in deps:
            if dep not in visited:
                visited.add(dep)
                queue.append(dep)
                live_set.add(dep)

    # ── Find duplicate content ───────────────────────────────────────────
    print("  Detecting duplicate files...")
    hash_map = defaultdict(list)
    for p in py_files:
        h = file_hash(p)
        if h:
            hash_map[h].append(p.name)
    duplicates = {h: names for h, names in hash_map.items() if len(names) > 1}

    # ── Classify all files ───────────────────────────────────────────────
    print("  Classifying files...\n")
    file_records = []
    category_counts = Counter()
    domain_counts = Counter()

    for p in all_files:
        cat = classify_file(p.name)
        dom = guess_domain(p.name)
        is_live = p.stem in live_set
        is_entry = p.name in live_entry_sh or p.name in live_entry_py
        import_count = len(imported_by.get(p.stem, set()))
        category_counts[cat] += 1
        domain_counts[dom] += 1

        file_records.append({
            "name": p.name,
            "stem": p.stem,
            "category": cat,
            "domain": dom,
            "is_live": is_live or is_entry,
            "is_entry_point": is_entry,
            "imported_by_count": import_count,
            "size_bytes": p.stat().st_size if p.exists() else 0,
        })

    # ── Sort: live first, then by import count ───────────────────────────
    file_records.sort(key=lambda r: (-int(r["is_live"]), -r["imported_by_count"]))

    # ── Identify canonical candidates ────────────────────────────────────
    # For each domain, find the most-imported or highest-versioned file
    domain_candidates = defaultdict(list)
    for r in file_records:
        if r["category"] == "python" or r["category"] == "versioned":
            domain_candidates[r["domain"]].append(r)

    canonical = {}
    for domain, candidates in domain_candidates.items():
        # Prefer live, then most imported
        live_cands = [c for c in candidates if c["is_live"]]
        if live_cands:
            canonical[domain] = sorted(live_cands, key=lambda x: -x["imported_by_count"])[0]["name"]
        elif candidates:
            # Pick highest version number or most imported
            def version_score(r):
                m = re.search(r'_v(\d+)', r["name"])
                return int(m.group(1)) if m else 0
            canonical[domain] = sorted(candidates, key=lambda x: (-version_score(x), -x["imported_by_count"]))[0]["name"]

    # ── Proposed folder structure ────────────────────────────────────────
    proposed_structure = {
        "core/ledger/":          "Double-entry ledger, posting engine, entries",
        "core/settlement/":      "Settlement, clearing, capture engines",
        "core/reconciliation/":  "Reconciliation, drift detection",
        "core/authorization/":   "Auth engine, fraud gate, spend controls",
        "core/card/":            "Card issuing, acquiring, virtual cards",
        "core/wallet/":          "Wallet projections, balance engine",
        "core/treasury/":        "Treasury, capital, reserves",
        "integrations/stripe/":  "Stripe webhooks, subscriptions, billing",
        "integrations/telegram/":"Telegram bot, command router",
        "integrations/ai/":      "AI engine, openrouter, brain",
        "infra/database/":       "DB connectors, migrations, schema",
        "infra/events/":         "Event bus, event queue, stream processors",
        "infra/bootstrap/":      "Genesis, seed, init scripts",
        "ops/":                  "Start/stop scripts, deployment, monitoring",
        "tests/":                "Chaos tests, harnesses, simulations",
        "_archive/":             "Backups, broken files, old patches (safe to ignore)",
    }

    # ── Build report ─────────────────────────────────────────────────────
    live_count = sum(1 for r in file_records if r["is_live"])
    dead_count = len(file_records) - live_count

    report = {
        "scan_time": datetime.now().isoformat(),
        "scan_dir": str(SCAN_DIR),
        "totals": {
            "all_files": len(all_files),
            "python_files": len(py_files),
            "shell_files": len(sh_files),
            "live_files": live_count,
            "dead_or_unknown": dead_count,
            "duplicates_found": len(duplicates),
        },
        "entry_points": {
            "shell": live_entry_sh,
            "python": live_entry_py,
        },
        "canonical_files_by_domain": canonical,
        "proposed_folder_structure": proposed_structure,
        "category_breakdown": dict(category_counts),
        "domain_breakdown": dict(domain_counts),
        "duplicate_files": list(duplicates.values())[:20],
        "files": file_records,
    }

    # ── Write JSON report ────────────────────────────────────────────────
    out_json = SCAN_DIR / "omega_scan_report.json"
    out_json.write_text(json.dumps(report, indent=2))
    print(f"  ✅ JSON report → {out_json}")

    # ── Write SYSTEM_MAP.md ──────────────────────────────────────────────
    write_system_map(report, SCAN_DIR / "SYSTEM_MAP.md")

    print(f"\n  🗺  SYSTEM_MAP.md written.\n")
    print_summary(report)

    return report

# ─────────────────────────────────────────────
# SYSTEM MAP WRITER
# ─────────────────────────────────────────────

def write_system_map(report, out_path):
    lines = []
    now = report["scan_time"]
    t = report["totals"]

    lines += [
        "# OMEGA BANK — SYSTEM MAP",
        f"_Generated: {now}_",
        "",
        "---",
        "",
        "## 📊 Overview",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Total root files | {t['all_files']} |",
        f"| Python files | {t['python_files']} |",
        f"| Shell scripts | {t['shell_files']} |",
        f"| Traced as LIVE | {t['live_files']} |",
        f"| Orphaned / unknown | {t['dead_or_unknown']} |",
        f"| Duplicate file contents | {t['duplicates_found']} |",
        "",
        "---",
        "",
        "## 🚀 Detected Entry Points",
        "",
        "These are the files most likely to START your system.",
        "",
    ]

    sh_eps = report["entry_points"]["shell"]
    py_eps = report["entry_points"]["python"]

    if sh_eps:
        lines.append("### Shell Entry Points")
        for f in sh_eps:
            lines.append(f"- `{f}`")
        lines.append("")
    else:
        lines += ["### Shell Entry Points", "_None of the known entry-point shell scripts were found at root._", ""]

    if py_eps:
        lines.append("### Python Entry Points")
        for f in py_eps:
            lines.append(f"- `{f}`")
        lines.append("")
    else:
        lines += ["### Python Entry Points", "_None of the known entry-point Python files were found at root._", ""]

    lines += [
        "---",
        "",
        "## 🏗️ Canonical File Per Domain",
        "",
        "These are the **recommended single file per domain** to keep and maintain.",
        "All other versions of the same concept can be archived.",
        "",
        "| Domain | Canonical File | Action |",
        "|--------|---------------|--------|",
    ]
    for domain, fname in sorted(report["canonical_files_by_domain"].items()):
        lines.append(f"| {domain} | `{fname}` | ✅ Keep |")
    lines.append("")

    lines += [
        "---",
        "",
        "## 📁 Proposed Clean Folder Structure",
        "",
        "Reorganize into this structure. Move files — don't delete.",
        "",
        "```",
        "omega_bank/",
    ]
    for folder, desc in report["proposed_folder_structure"].items():
        lines.append(f"  {folder:<35} # {desc}")
    lines += ["```", ""]

    lines += [
        "---",
        "",
        "## 🗂️ File Breakdown by Category",
        "",
        "| Category | Count |",
        "|----------|-------|",
    ]
    for cat, count in sorted(report["category_breakdown"].items(), key=lambda x: -x[1]):
        lines.append(f"| {cat} | {count} |")
    lines.append("")

    lines += [
        "---",
        "",
        "## 🔬 File Breakdown by Domain",
        "",
        "| Domain | Count |",
        "|--------|-------|",
    ]
    for dom, count in sorted(report["domain_breakdown"].items(), key=lambda x: -x[1]):
        lines.append(f"| {dom} | {count} |")
    lines.append("")

    if report["duplicate_files"]:
        lines += [
            "---",
            "",
            "## 👯 Duplicate Files (identical content)",
            "",
            "These files have the exact same content. Keep one, archive the rest.",
            "",
        ]
        for group in report["duplicate_files"]:
            lines.append(f"- {' = '.join(group)}")
        lines.append("")

    lines += [
        "---",
        "",
        "## 🔴 Files to Archive (not traced as live)",
        "",
        "These files were NOT reachable from any entry point.",
        "Move to `_archive/` — do not delete yet.",
        "",
        "| File | Category | Domain |",
        "|------|----------|--------|",
    ]
    dead_files = [r for r in report["files"] if not r["is_live"]]
    for r in dead_files[:100]:  # cap at 100 for readability
        lines.append(f"| `{r['name']}` | {r['category']} | {r['domain']} |")
    if len(dead_files) > 100:
        lines.append(f"| _...and {len(dead_files)-100} more_ | | |")
    lines.append("")

    lines += [
        "---",
        "",
        "## ✅ Files Traced as LIVE",
        "",
        "These files are reachable from your entry points.",
        "",
        "| File | Domain | Entry Point? |",
        "|------|--------|-------------|",
    ]
    live_files = [r for r in report["files"] if r["is_live"]]
    for r in live_files:
        ep = "⭐ YES" if r["is_entry_point"] else ""
        lines.append(f"| `{r['name']}` | {r['domain']} | {ep} |")
    lines.append("")

    lines += [
        "---",
        "",
        "## 🧭 Recommended Next Steps",
        "",
        "1. **Run your live system** via one of the entry points above and confirm it starts.",
        "2. **Create `_archive/`** folder and move all dead/backup/patch files into it.",
        "3. **Create the folder structure** above and move live files into their domain folders.",
        "4. **Pick one canonical file per domain** from the table above.",
        "5. **Delete or consolidate** versioned duplicates (`_v1`, `_v2`, etc.) after testing.",
        "6. **Add a `README.md`** that documents how to start the system.",
        "",
        "_This map was auto-generated. Verify with your own knowledge before making changes._",
    ]

    out_path.write_text("\n".join(lines))

# ─────────────────────────────────────────────
# TERMINAL SUMMARY
# ─────────────────────────────────────────────

def print_summary(report):
    t = report["totals"]
    print("=" * 55)
    print("  OMEGA CODEBASE SCAN COMPLETE")
    print("=" * 55)
    print(f"  Total files scanned:     {t['all_files']}")
    print(f"  Traced as LIVE:          {t['live_files']}")
    print(f"  Orphaned / unknown:      {t['dead_or_unknown']}")
    print(f"  Duplicate file groups:   {t['duplicates_found']}")
    print()
    print("  Entry points found:")
    for f in report["entry_points"]["shell"] or ["(none found)"]:
        print(f"    SH → {f}")
    for f in report["entry_points"]["python"] or ["(none found)"]:
        print(f"    PY → {f}")
    print()
    print("  Canonical files by domain:")
    for domain, fname in sorted(report["canonical_files_by_domain"].items()):
        print(f"    {domain:<20} → {fname}")
    print()
    print("  Output files written:")
    print("    → omega_scan_report.json")
    print("    → SYSTEM_MAP.md")
    print("=" * 55)
    print()

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == "__main__":
    scan()
