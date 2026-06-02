from decimal import Decimal
from truth_scanner import scan_bank, scan_ledger, scan_fx

CAPITAL_ANCHOR = Decimal("56000000000.00")


# ─────────────────────────────────────────────
# CORE GRAPH COMPILER (PURE FUNCTION)
# ─────────────────────────────────────────────

def compile_graph():
    bank = scan_bank()
    ledger = scan_ledger()
    fx = scan_fx()

    graph = {
        "bank_view": bank,
        "ledger_view": ledger,
        "fx_view": fx,
    }

    return graph


# ─────────────────────────────────────────────
# CAPITAL VIEW (DERIVED ONLY)
# ─────────────────────────────────────────────

def build_capital_view(accounts):
    if not accounts:
        return {}

    per = CAPITAL_ANCHOR / Decimal(len(accounts))

    return {k: per for k in accounts.keys()}
