# 🔱 OMEGA TREASURY ENGINE — SIGNING + FRAUD + SETTLEMENT PIPELINE

## OBJECTIVE
Upgrade Omega Treasury from simple spend engine → Stripe-level settlement system:

✔ cryptographic signing per transaction  
✔ fraud scoring gate before spend execution  
✔ deterministic settlement finality  
✔ immutable audit trail  
✔ replay-safe ledger state  

---

# 🔥 FINAL ARCHITECTURE

Telegram (UI ONLY)
    ↓
control_plane_api (routing)
    ↓
spend_treasury (authoritative spend gate)
    ↓
fraud_gate (risk scoring)
    ↓
signing_engine (cryptographic authorization)
    ↓
ledger_postings (double-entry truth layer)

---

# 🔐 MODULE 1 — TRANSACTION SIGNING LAYER

Every transaction MUST be signed:

```python id="sig1"
import hashlib
import json

def sign_transaction(payload: dict, secret: str) -> str:
    canonical = json.dumps(payload, sort_keys=True).encode()
    return hashlib.sha256(canonical + secret.encode()).hexdigest()
