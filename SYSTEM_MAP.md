# OMEGA BANK — SYSTEM MAP
_Generated: 2026-06-05T19:16:00.399344_

---

## Overview

| Metric | Value |
|--------|-------|
| Total root files | 1084 |
| Python files | 820 |
| Shell scripts | 85 |
| Traced as LIVE | 55 |
| Orphaned/unknown | 1029 |
| Duplicate content groups | 3 |

---

## Entry Points

### Shell
- `OMEGA_RUN_FULL_STACK.sh`
- `RUN_OMEGA_STACK.sh`
- `start_stack.sh`
- `start.sh`
- `start_all.sh`
- `omega_bootstrap.sh`
- `OMEGA_RUN_CORE.sh`
- `run_omega_final.sh`
- `start_omega_stack.sh`
- `OMEGA_RUN_FULL_STACK.sh`

### Python
- `start.py`
- `omega_kernel.py`
- `omega_bank_core.py`
- `omega_bank_live.py`
- `bank_live.py`
- `omega_bootstrap.py`

---

## Canonical File Per Domain

Keep these. Archive everything else in the same domain.

| Domain | Canonical File |
|--------|---------------|
| ai | `ai.py` |
| authorization | `omega_spend_gate.py` |
| bootstrap | `omega_bootstrap.py` |
| card | `omega_treasury_card_engine.py` |
| database | `omega_db.py` |
| event_bus | `omega_event_bus.py` |
| fraud | `omega_fraud_engine.py` |
| ledger | `build_postings_from_events_kernel_v9_fixed.py` |
| misc | `omega_v5_engine_config.py` |
| ops | `OMEGA_RUN_CORE.sh` |
| reconciliation | `omega_reconcile_watch.py` |
| settlement | `omega_settlement_worker.py` |
| stripe | `omega_subscription_handler_safe_v3.py` |
| telegram | `omega_telegram_commands.py` |
| test | `omega_v4_certification_harness.py` |
| treasury | `omega_recapitalization_v2.py` |
| wallet | `omega_wallet_projection_v8.sql` |

---

## Proposed Folder Structure

```
omega_bank/
  core/ledger/                       # Double-entry ledger, posting engine, entries
  core/settlement/                   # Settlement, clearing, capture engines
  core/reconciliation/               # Reconciliation, drift detection
  core/authorization/                # Auth engine, fraud gate, spend controls
  core/card/                         # Card issuing, acquiring, virtual cards
  core/wallet/                       # Wallet projections, balance engine
  core/treasury/                     # Treasury, capital, reserves
  integrations/stripe/               # Stripe webhooks, subscriptions, billing
  integrations/telegram/             # Telegram bot, command router
  integrations/ai/                   # AI engine, openrouter, brain
  infra/database/                    # DB connectors, migrations, schema
  infra/events/                      # Event bus, event queue, stream processors
  infra/bootstrap/                   # Genesis, seed, init scripts
  ops/                               # Start/stop scripts, deployment, monitoring
  tests/                             # Chaos tests, harnesses, simulations
  _archive/                          # Backups, broken files, old patches
```

---

## Live Files

| File | Domain | Entry? |
|------|--------|--------|
| `omega_db.py` | database |  |
| `omega_db_registry.py` | database |  |
| `omega_event_bus.py` | event_bus |  |
| `omega_control_plane_api.py` | misc |  |
| `omega_event_router.py` | misc |  |
| `omega_safety.py` | misc |  |
| `omega_ledger_post.py` | ledger |  |
| `omega_spend_gate.py` | authorization |  |
| `omega_bootstrap.py` | bootstrap | YES |
| `omega_bootstrap.sh` | bootstrap | YES |
| `omega_telegram_commands.py` | telegram |  |
| `omega_treasury_card_engine.py` | card |  |
| `bank_live.py` | misc | YES |
| `env_loader_patch.py` | misc |  |
| `invariant_engine.log` | misc |  |
| `invariant_engine.py` | misc |  |
| `omega_bridge.py` | misc |  |
| `omega_card_acquiring_engine.py` | card |  |
| `omega_ceo_interface.py` | misc |  |
| `omega_fraud_engine.py` | fraud |  |
| `omega_merchant_processor.py` | misc |  |
| `omega_risk_engine.py` | misc |  |
| `omega_schema_translate.py` | misc |  |
| `omega_v5_engine_config.py` | misc |  |
| `OMEGA_RUN_CORE.sh` | ops | YES |
| `OMEGA_RUN_FULL_STACK.sh` | ops | YES |
| `RUN_OMEGA_STACK.sh` | ops | YES |
| `ai.py` | ai |  |
| `build_postings_from_events_kernel_v9_fixed.py` | ledger |  |
| `generate_replay_events_kernel_strict_v1.py` | misc |  |
| `invariant_engine_kernel_stable.py` | misc |  |
| `omega_bank_core.py` | misc | YES |
| `omega_bank_live.py` | misc | YES |
| `omega_control_plane_terminal.py` | misc |  |
| `omega_execution_worker.py` | misc |  |
| `omega_issuing_client.py` | misc |  |
| `omega_kernel.py` | misc | YES |
| `omega_ledger.db` | ledger |  |
| `omega_ledger.json` | ledger |  |
| `omega_ledger.py` | ledger |  |
| `omega_ledger.sql` | ledger |  |
| `omega_ledger_stream.py` | ledger |  |
| `omega_reconcile_watch.py` | reconciliation |  |
| `omega_replay_runtime_v1_fixed.py` | misc |  |
| `omega_settlement_worker.py` | settlement |  |
| `omega_telegram.log` | telegram |  |
| `omega_telegram.py` | telegram |  |
| `omega_telegram_router.py` | telegram |  |
| `run_omega_final.sh` | ops | YES |
| `settlement_worker.py` | settlement |  |
| `start.py` | misc | YES |
| `start.sh` | misc | YES |
| `start_all.sh` | ops | YES |
| `start_omega_stack.sh` | ops | YES |
| `start_stack.sh` | ops | YES |

---

## Dead / Orphaned Files (move to _archive/)

| File | Category | Domain |
|------|----------|--------|
| `omega_db_kernel_v1.py` | versioned | database |
| `omega_event_bus_core_v1.py` | versioned | event_bus |
| `omega_env_loader_v1.py` | versioned | misc |
| `truth_scanner.py` | python | misc |
| `config.py` | python | misc |
| `omega_env_bootstrap_v1.py` | versioned | bootstrap |
| `omega_global_truth_scanner_v3.py` | versioned | misc |
| `omega_contracts.py` | python | misc |
| `omega_import_guard.py` | python | misc |
| `omega_settlement_engine_v1.py` | versioned | settlement |
| `omega_balance_formatter_patch.py` | python | wallet |
| `omega_merkle_finality_engine.py` | python | misc |
| `omega_money_router.py` | python | misc |
| `omega_runtime_safety_v3.py` | versioned | misc |
| `omega_state_machine.py` | python | misc |
| `omega_subscription_persistence_engine_v1.py` | versioned | stripe |
| `omega_transactional_event_store.py` | python | misc |
| `bank` | other | misc |
| `bank.py` | python | misc |
| `event_ledger_engine.py` | python | ledger |
| `fix_paths.py` | patch/fix | misc |
| `graph_contract.py` | python | misc |
| `graph_serializer.py` | python | misc |
| `liquidity_engine.py` | python | misc |
| `omega_balance_bridge.py` | python | wallet |
| `omega_balance_engine_patch.py` | python | wallet |
| `omega_bank_core_patch.py` | python | misc |
| `omega_cfo_net_worth_engine_v1.py` | versioned | misc |
| `omega_crm_state_machine_v1.py` | versioned | misc |
| `omega_enforcement_gate_v1.py` | versioned | misc |
| `omega_env_guard.py` | python | misc |
| `omega_event_bus_v3.py` | versioned | event_bus |
| `omega_execution_queues.py` | python | misc |
| `omega_ledger_engine.py` | python | ledger |
| `omega_ledger_formatter_patch.py` | python | ledger |
| `omega_ledger_notary.py` | python | ledger |
| `omega_ledger_post_v3.py` | versioned | ledger |
| `omega_ledger_query.py` | python | ledger |
| `omega_ledger_read_engine.py` | python | ledger |
| `omega_reconciliation_engine_v1.py` | versioned | reconciliation |
| `omega_replay_kernel.py` | python | misc |
| `omega_runtime_router.py` | python | misc |
| `omega_safe_logger.py` | python | misc |
| `omega_settlement_consensus.py` | python | settlement |
| `omega_settlement_contract_v2.py` | versioned | settlement |
| `omega_settlement_contracts_v1.py` | versioned | settlement |
| `omega_settlement_state_machine_v1.py` | versioned | settlement |
| `omega_spend_engine.py` | python | misc |
| `omega_stripe_binding_layer_v1.py` | versioned | stripe |
| `omega_wallet_resolver_patch.py` | python | wallet |
| `omega_world_test_generator_v3.py` | versioned | test |
| `patch_add_webhook_to_api.py` | patch/fix | stripe |
| `stripe_event_bridge.py` | python | stripe |
| `system_state.py` | python | misc |
| `webhook_route_patch.py` | python | stripe |
| `account_registry.py` | python | misc |
| `ai_brain.py` | python | ai |
| `authorization_engine.py` | python | authorization |
| `bank_hardened_wrapper.py` | python | misc |
| `card_issuer.py` | python | card |
| `command_router.py` | python | telegram |
| `financial_kernel_v1.py` | versioned | misc |
| `financial_kernel_validator_v1.py` | versioned | misc |
| `fix_system_account_mapping_v1.py` | patch/fix | misc |
| `fraud_engine.py` | python | fraud |
| `graph_encoder.py` | python | misc |
| `ledger_write.py` | python | ledger |
| `mailbot1.py` | python | misc |
| `merchant.py` | python | misc |
| `nexus_drift_guard.py` | python | reconciliation |
| `omega_acquisition_engine_v1.py` | versioned | misc |
| `omega_ai_engine.py` | python | ai |
| `omega_approvals.py` | python | misc |
| `omega_balance_wire_patch.py` | python | wallet |
| `omega_bank_global_fix.py` | python | misc |
| `omega_bank_output_hardener.py` | python | misc |
| `omega_card_registry_engine.py` | python | card |
| `omega_card_swipe_engine.py` | python | card |
| `omega_card_wallet_link.py` | python | card |
| `omega_cash_balance_engine_v1.py` | versioned | wallet |
| `omega_cfo_identity_unifier_v1.py` | versioned | misc |
| `omega_db_alignment_fix_v1.py` | versioned | database |
| `omega_db_bootstrap_v1.py` | versioned | database |
| `omega_distributed_reconciliation_bridge.py` | python | reconciliation |
| `omega_event_chain_v1.py` | versioned | misc |
| `omega_event_factory.py` | python | misc |
| `omega_event_wiring_patch_v1.py` | versioned | misc |
| `omega_execution_gate.py` | python | misc |
| `omega_external_audit_api.py` | python | misc |
| `omega_financial_consensus_engine_v1.py` | versioned | misc |
| `omega_fix_settlement_binding_v1.py` | versioned | settlement |
| `omega_genesis_v2.py` | versioned | bootstrap |
| `omega_idempotency_contract_v1.py` | versioned | misc |
| `omega_idempotency_guard_v2.py` | versioned | misc |
| `omega_institutional_accounts_v2.py` | versioned | misc |
| `omega_kernel_freeze_guard.py` | python | misc |
| `omega_lead_scraper.py` | python | misc |
| `omega_ledger_identity_projection_bridge_v1.py` | versioned | ledger |
| `omega_ledger_sanitizer_v1.py` | versioned | ledger |
| `omega_liquidity_engine.py` | python | misc |
| `omega_live_outbound_engine_v1.py` | versioned | misc |
| `omega_money_format.py` | python | misc |
| `omega_policy_engine.py` | python | misc |
| `omega_postgres.py` | python | database |
| `omega_psycopg_adapter_v2.py` | versioned | misc |
| `omega_real_lead_scraper_v1.py` | versioned | misc |
| `omega_reconciliation_bridge_patch_v1.py` | versioned | reconciliation |
| `omega_replay_engine.py` | python | misc |
| `omega_replay_engine.sh` | shell | misc |
| `omega_reply_intelligence_v1.py` | versioned | misc |
| `omega_revenue_pipeline_v1.py` | versioned | misc |
| `omega_secure_env.py` | python | misc |
| `omega_sendgrid_adapter_v1.py` | versioned | misc |
| `omega_settlement_engine.py` | python | settlement |
| `omega_shell.py` | python | misc |
| `omega_signing_engine.py` | python | misc |
| `omega_snapshot_contract_patch_v1.py` | versioned | misc |
| `omega_sql_guard.py` | python | misc |
| `omega_sql_patch_boot.py` | python | misc |
| `omega_sqlite_override.py` | python | database |
| ...and 909 more | | |

---

## Duplicate File Groups (identical content)

- ai_safe.py = fix_oauth.py = omega_path_fix.py
- omega_genesis_v2.py = omega_genesis_v3.py
- omega_money_format_patch.py = patch_money_format.py

---

## Next Steps

1. Confirm which entry point starts your live system.
2. Create `_archive/` and move dead files into it.
3. Create the folder structure above.
4. For each domain, keep only the canonical file.
5. Add a README.md documenting how to start the system.