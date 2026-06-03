# 🔱 OMEGA FINTECH — TREASURY-ONLY SPEND ARCHITECTURE

## CURRENT PROBLEM (LEGACY STATE)

Telegram Bot
    ↓
control_plane_api.py
    ↓
ledger_postings (DIRECT WRITES ❌)

This allows:
- unauthorized ledger mutations
- broken custody isolation
- inconsistent balances

---

## FIXED ARCHITECTURE (MANDATORY)

Telegram UI (NO MONEY LOGIC)
    ↓
control_plane_api.py (ROUTER ONLY)
    ↓
spend_treasury()  ← ONLY AUTHORIZED SPEND ENGINE
    ↓
ledger_postings (SOURCE OF TRUTH ONLY)

---

## RULE #1 — ABSOLUTE FINANCIAL INVARIANT

ALL monetary operations MUST pass through:

    omega_spend_gate.spend_treasury()

NO EXCEPTIONS:
- transfer_funds ❌
- direct SQL inserts ❌
- wallet edits ❌
- control plane bypass ❌

---

## RULE #2 — TELEGRAM IS PURE UI LAYER

Telegram bot responsibilities ONLY:
- input parsing
- PIN authentication
- UI rendering
- calling control_plane_api ONLY

Telegram MUST NEVER:
- write ledger
- compute balances
- modify accounts

---

## RULE #3 — CONTROL PLANE REFACTOR

### BEFORE (INVALID)
transfer_funds() → writes ledger directly

### AFTER (VALID)
transfer_funds() → calls spend_treasury()

---

## RULE #4 — TREASURY WALLET IS SINGLE SOURCE OF SPEND AUTHORITY

Only account allowed to execute DEBIT:

    THOMAS_LEE_HARVEY_TREASURY

All other accounts:
- CREDIT ONLY
- NON-SPENDABLE

---

## RULE #5 — TRANSACTION FLOW (FINAL)

User → Telegram
    ↓
PIN Auth Verified
    ↓
control_plane_api.transfer_funds()
    ↓
spend_treasury()
    ↓
ledger_postings (DEBIT + CREDIT atomic write)

---

## RULE #6 — AUDIT SAFETY

Every transaction MUST produce:
- event_id
- treasury debit
- recipient credit
- immutable ledger entry

---

## RESULT

✔ No fake balances
✔ No UI-ledger coupling
✔ No multi-source money truth
✔ Stripe-grade custody isolation
✔ Treasury becomes sole spend engine

