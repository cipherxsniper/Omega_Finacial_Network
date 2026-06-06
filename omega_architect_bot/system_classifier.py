
KEYWORDS = {
    "bank": ["bank", "account", "wallet", "balance"],
    "ledger": ["ledger", "posting", "event", "entry"],
    "settlement": ["settlement", "clearing", "finality"],
    "treasury": ["treasury", "capital", "liquidity"],
    "card": ["card", "acquiring", "issuer"],
    "fraud": ["fraud", "risk", "velocity"],
    "telegram": ["telegram", "bot", "handler"],
    "runtime": ["runtime", "orchestrator", "runner"]
}


def classify(path: str):
    p = path.lower()

    tags = []
    for k, words in KEYWORDS.items():
        if any(w in p for w in words):
            tags.append(k)

    return tags if tags else ["unknown"]
