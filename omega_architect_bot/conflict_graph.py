
def detect_conflicts(files):
    conflicts = {}

    keywords = ["bank", "ledger", "settlement", "orchestrator", "core"]

    for k in keywords:
        matches = [f for f in files if k in f.lower()]
        if len(matches) > 1:
            conflicts[k] = matches

    return conflicts
