import os
import re

IGNORE_DIRS = {
    ".git",
    "__pycache__",
    "checkpoints_latest",
    ".venv",
    "node_modules",
}

SUSPICIOUS_VALUES = [
    r"AKIA[0-9A-Z]{16}",      # aws-like
    r"sk_live_",              # stripe-like
    r"secret[0-9A-Za-z]{10,}",
    r"password\s*=\s*['\"][^'\"]+['\"]",
]

SAFE_KEYWORDS = {
    "token = None",
    "secret = None",
    "api_key = None",
    "password = None",
}

def is_ignored(path):
    return any(x in path.split(os.sep) for x in IGNORE_DIRS)


def is_false_positive(line: str) -> bool:
    # allow schema definitions and empty placeholders
    for k in SAFE_KEYWORDS:
        if k in line:
            return True
    return False


def scan_file(path):
    if is_ignored(path):
        return []

    findings = []

    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f, 1):

                if is_false_positive(line):
                    continue

                for pattern in SUSPICIOUS_VALUES:
                    if re.search(pattern, line):
                        findings.append({
                            "file": path,
                            "line": i,
                            "match": pattern,
                            "content": line.strip()
                        })
    except Exception:
        pass

    return findings


def scan_repo(root="."):
    results = []

    for base, _, files in os.walk(root):
        if is_ignored(base):
            continue

        for file in files:
            if file.endswith(".py"):
                results.extend(scan_file(os.path.join(base, file)))

    return results


def run_guard():
    findings = scan_repo()

    print("🔱 OMEGA DRIFT GUARD v2 (SEMANTIC)")
    print(f"FILES FLAGGED: {len(set(f['file'] for f in findings))}")
    print(f"TOTAL FINDINGS: {len(findings)}")

    for f in findings[:15]:
        print(f"❌ {f['file']}:{f['line']} -> {f['match']}")

    return findings


if __name__ == "__main__":
    run_guard()
