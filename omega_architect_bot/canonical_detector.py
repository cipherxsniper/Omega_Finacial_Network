from system_classifier import classify

def detect_canonical(files):
    canonical = {
        "bank": None,
        "ledger": None,
        "settlement": None,
        "treasury": None,
        "card": None,
        "runtime": None
    }

    scored = {
        "bank": {},
        "ledger": {},
        "settlement": {},
        "treasury": {},
        "card": {},
        "runtime": {}
    }

    for f in files:
        tags = classify(f)

        for t in tags:
            if t in scored:
                scored[t][f] = scored[t].get(f, 0) + 1

    # pick highest frequency / longest name heuristic
    for domain, candidates in scored.items():
        if not candidates:
            continue
        canonical[domain] = max(candidates.keys(), key=lambda x: len(x))

    return canonical
