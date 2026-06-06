import json
from repo_scanner import scan_repo
from canonical_detector import detect_canonical
from conflict_graph import detect_conflicts

def generate_report():
    files = scan_repo()

    report = {
        "total_files": len(files),
        "canonical_systems": detect_canonical(files),
        "conflicts": detect_conflicts(files)
    }

    return report


if __name__ == "__main__":
    print(json.dumps(generate_report(), indent=2))
