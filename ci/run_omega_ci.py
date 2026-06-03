from ci._bootstrap import *

from omega_merkle_finality_engine import create_merkle_engine
from omega_reconciliation_firewall import create_firewall
from omega_external_audit_api import create_audit_api

# FIX: guard optional module import safely
try:
    from omega_distributed_reconciliation_bridge import create_reconciliation_bridge
except Exception:
    create_reconciliation_bridge = None

import sys

def run_ci():
    print("🔱 OMEGA CI START")

    engine = create_merkle_engine()
    firewall = create_firewall(engine)
    api = create_audit_api(engine)

    bridge = create_reconciliation_bridge(engine) if create_reconciliation_bridge else None

    # -----------------------
    # CORE TEST
    # -----------------------
    engine.append({'type':'CREDIT','wallet':'A','amount':100})
    engine.append({'type':'TRANSFER','from':'A','to':'B','amount':40})
    engine.append({'type':'DEBIT','wallet':'B','amount':10})

    snap = engine.snapshot()
    assert snap["event_count"] == 3

    # -----------------------
    # MERKLE TEST
    # -----------------------
    root = engine.root()
    assert isinstance(root, str) and len(root) > 10

    # -----------------------
    # AUDIT TEST
    # -----------------------
    audit = api.get_audit_snapshot()
    assert "signature" in audit

    print("✅ CI PASSED")

if __name__ == "__main__":
    run_ci()
