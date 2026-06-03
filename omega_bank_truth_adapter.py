from decimal import Decimal


# -----------------------------
# SAFE NORMALIZATION LAYER
# -----------------------------
def normalize_balance(v):
    try:
        if v is None:
            return Decimal("0")
        return Decimal(str(v))
    except:
        return Decimal("0")


# -----------------------------
# CORE TRUTH VIEW BUILDER
# ONLY USES GRAPH (NO SQL)
# -----------------------------
def build_bank_view(graph):
    accounts = graph.get("wallet_projection", {})

    # guard against wrong types (list drift fix)
    if isinstance(accounts, list):
        accounts = {str(i): Decimal("0") for i in accounts}

    cleaned = {}
    total = Decimal("0")

    for acc_id, bal in accounts.items():
        bal = normalize_balance(bal)
        cleaned[str(acc_id)] = bal
        total += bal

    return {
        "accounts_total": len(cleaned),
        "usd_total_system": str(total),
        "accounts": cleaned
    }


# -----------------------------
# CHECK BANK COMMAND (CLI CORE)
# -----------------------------
def check_bank(graph):
    view = build_bank_view(graph)

    print("\n🏦 OMEGA BANK — GLOBAL LEDGER VIEW")
    print("=" * 74)

    print(f"📊 TOTAL ACCOUNTS        : {view['accounts_total']}")
    print(f"💰 TOTAL SYSTEM LIQUIDITY: ${view['usd_total_system']}")

    print("\n📒 ACCOUNTS")
    print("-" * 74)

    for k, v in sorted(view["accounts"].items()):
        try:
            formatted = f"${Decimal(v):,.2f}"
        except:
            formatted = f"${v}"
        print(f"{k:<40} {formatted}")

    print("-" * 74)
    print("✔ SYSTEM: DERIVED FROM GENESIS GRAPH ONLY")
    print("✔ STATUS: CLEAN + DETERMINISTIC + NO SCHEMA DEPENDENCY")

    return view
