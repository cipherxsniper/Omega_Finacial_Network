# 🔱 OMEGA SINGLE SPEND POLICY

## RULE

There is ONLY ONE financial write path:

    omega_spend_gate.spend_treasury()

## FORBIDDEN:

- Any other spend_treasury definition
- Direct ledger_postings inserts outside spend_gate
- Control plane direct writes
- Card engine direct writes

## ALLOWED:

- omega_spend_gate.spend_treasury ONLY
