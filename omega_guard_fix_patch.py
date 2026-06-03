import os
import re

IGNORE_DIRS = {
    ".git",
    "__pycache__",
    "checkpoints_latest",
    "node_modules",
    ".venv",
}

SECRET_PATTERNS = [
    r"api[_-]?key\s*=",
    r"token\s*=",
    r"secret\s*=",
    r"password\s*=",
]

def should_ignore(path: str) -> bool:
    return any(part in IGNORE_DIRS for part in path.split(os.sep))


def scan_file(path: str):
    if should_ignore(path):
        return []

    findings = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f, 1):
                for pattern in SECRET_PATTERNS:
                    if re.search(pattern, line, re.IGNORECASE):
                        findings.append({
                            "file": path,
                            "line": i,
                            "pattern": pattern,
                            "content": line.strip()
                        })
    except Exception:
        pass

    return findings


def scan_repo(root="."):
    results = []

    for base, _, files in os.walk(root):
        if should_ignore(base):
            continue

        for file in files:
            if file.endswith(".py"):
                full_path = os.path.join(base, file)
                results.extend(scan_file(full_path))

    return results


def run_guard():
    findings = scan_repo()

    print("🔱 OMEGA DRIFT GUARD CLEAN SCAN")
    print(f"FILES FLAGGED: {len(set(f['file'] for f in findings))}")
    print(f"TOTAL FINDINGS: {len(findings)}")

    for f in findings[:10]:
        print(f"❌ {f['file']}:{f['line']} -> {f['pattern']}")

    return findings


if __name__ == "__main__":
    run_guard()
