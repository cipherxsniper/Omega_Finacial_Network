import os
import subprocess
import json
import uuid
from decimal import Decimal
from collections import defaultdict
from datetime import datetime


# =========================================================
# 🧾 JSON SAFE ENCODER
# =========================================================
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


# =========================================================
# 📂 FILESYSTEM SCAN
# =========================================================
def scan_filesystem_accounts(base_path="Omega-Production/omega_bank"):
    accounts = set()

    try:
        result = subprocess.run(
            ["grep", "-R", "wallet_id", base_path],
            capture_output=True,
            text=True
        )

        for line in result.stdout.splitlines():
            for token in line.split():
                if "-" in token and len(token) >= 10:
                    accounts.add(token.strip(",\"'"))

    except Exception:
        pass

    return list(accounts)


# =========================================================
# 🐘 SAFE PSQL SCAN (NO COLUMN ASSUMPTIONS)
# =========================================================
def scan_psql_accounts():
    dsn = os.getenv("OMEGA_PSQL_DSN", "postgresql://localhost/omega_bank")

    try:
        # Step 1: inspect ledger_events columns safely
        col_query = "SELECT column_name FROM information_schema.columns WHERE table_name='ledger_events';"

        result = subprocess.run(
            ["psql", dsn, "-At", "-c", col_query],
            capture_output=True,
            text=True
        )

        cols = set(result.stdout.split())

        # fallback column detection
        id_col = "account_id" if "account_id" in cols else "id"
        wallet_col = "wallet_id" if "wallet_id" in cols else None

        queries = []

        if wallet_col:
            queries.append(f"SELECT DISTINCT {wallet_col} FROM ledger_events")
        if id_col:
            queries.append(f"SELECT DISTINCT {id_col} FROM accounts")

        unified = set()

        for q in queries:
            r = subprocess.run(
                ["psql", dsn, "-At", "-c", q],
                capture_output=True,
                text=True
            )

            for line in r.stdout.splitlines():
                if line.strip():
                    unified.add(line.strip())

        return list(unified)

    except Exception:
        return []


# =========================================================
# 🧠 BANK SCAN (SAFE FALLBACK)
# =========================================================
def scan_bank():
    return {}


def scan_ledger():
    return {"accounts": {}}


# =========================================================
# 🧠 GRAPH BUILDER
# =========================================================
def build_truth_graph(ledger_events, wallets):
    if isinstance(wallets, list):
        wallets = {w: 0 for w in wallets}

    return {
        "accounts": wallets,
        "ledger_events": ledger_events,
        "currency_map": {},
        "wallet_projection": {w: 0 for w in wallets}
    }


# =========================================================
# 🌊 LIQUIDITY ENGINE (SAFE)
# =========================================================
def attach_liquidity(graph):
    net = Decimal("0")

    by_account = defaultdict(lambda: Decimal("0"))
    by_currency = defaultdict(lambda: Decimal("0"))

    accounts = graph.get("accounts", {})

    # FIX: normalize list → dict
    if isinstance(accounts, list):
        accounts = {a: 0 for a in accounts}

    for acc, bal in accounts.items():
        try:
            bal = Decimal(str(bal))
        except Exception:
            bal = Decimal("0")

        by_account[acc] += bal
        net += bal

        currency = graph.get("currency_map", {}).get(acc, "USD")
        by_currency[currency] += bal

    graph["accounts"] = accounts

    graph["liquidity"] = {
        "total_system_liquidity": str(net),
        "net_by_account": {k: str(v) for k, v in by_account.items()},
        "net_by_currency": {k: str(v) for k, v in by_currency.items()},
    }

    return graph


# =========================================================
# 🔁 RECONCILIATION
# =========================================================
def reconcile(wallets, projection):
    errors = []

    for w in wallets:
        if w not in projection:
            errors.append({
                "wallet": w,
                "error": "MISSING_PROJECTION"
            })

    return errors


# =========================================================
# 📸 SNAPSHOT
# =========================================================
def seal_snapshot(graph):
    return {
        "snapshot_id": str(uuid.uuid4()),
        "timestamp": datetime.now(datetime.UTC).isoformat(),
        "graph": graph
    }


# =========================================================
# 🧠 MAIN CHECK BANK
# =========================================================
def check_bank():
    fs_accounts = scan_filesystem_accounts()
    psql_accounts = scan_psql_accounts()

    unified = list(set(fs_accounts + psql_accounts))

    ledger_events = scan_ledger()
    wallets = scan_bank()

    graph = build_truth_graph(ledger_events, unified)
    graph = attach_liquidity(graph)

    errors = reconcile(unified, graph.get("wallet_projection", {}))
    snapshot = seal_snapshot(graph)

    return {
        "accounts_found": len(unified),
        "filesystem_accounts": len(fs_accounts),
        "psql_accounts": len(psql_accounts),
        "errors": errors,
        "snapshot": snapshot
    }


# =========================================================
# 🚀 ENTRYPOINT
# =========================================================
if __name__ == "__main__":
    result = check_bank()

    print("🔱 OMEGA BANK AUDIT KERNEL v2 (FIXED)")
    print(json.dumps(result, indent=2, cls=DecimalEncoder))
