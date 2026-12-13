# Block B — Cross-Stage Integration Verification

- Document revision: 0.2
- Date: 2026-12-12 (America/Costa_Rica)
- Executor: Claude (technical executor)
- Reviewers: Oscar (owner) and ChatGPT (auditor)
- Status: ACCEPTED by the owner on 2026-12-12 after ChatGPT's independent review. D-04 resolved as in §4.
- Original status (rev 0.1): ready for auditor and owner review.

V1 integration evidence is contract evidence built from synthetic or
fictitious fixtures. It is not empirical trading evidence and authorizes
nothing operational.

## 1. Baseline

| Item | Value |
| --- | --- |
| Branch / HEAD | `main` / `2b16c49` (2026-12-12 18:01 -0600) |
| Pre-existing uncommitted changes (preserved) | Block A remediation: `M` Stage 05 `inputs_contract.py`, `candidate_registry.py`, `strategy_closure.py`, `docs/09_strategy_quality_gates.md`; `M` Stage 06 `adapters/strategy_dossier_adapter.py`; `??` Stage 05 `tests/test_audit_remediation_a01_a02.py`, Stage 06 `tests/test_strategy_dossier_adapter_stage05_validation.py`, `99 History/V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md`; `D` old evidence path under `99 History/V1 Closure/`; `M 99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md`; `M .DS_Store`; `?? .claude/settings.local.json` |
| Commit during this block | owner manual commit `b35b369` (2026-12-12 18:24 -0600) committed the Block A remediation and the preceding tracker/evidence updates; HEAD at the end of Block B is `b35b369` |
| Environment | owner machine Linux VM shell; Python 3.10.12; isolated venv outside the repository: pytest 9.2.0, pandas 2.3.3, pyarrow 25.0.1, jsonschema 4.26.0, prefect 3.6.29 (pinned in `poetry.lock`; installed during this block for Stage 03 orchestration tests, see §6) |
| Execution flags | `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider` |

## 2. Scope and acceptance criteria

Scope authorized 2026-12-12: review and re-verify the mandatory 06 → 07 → 08
test; classify every handoff and resolve D-04; add one focused 04 → 05
source-status drift test; verify documentary handoffs 08 → 09, 09 → 10,
10 → 11 on both sides. Out of scope: full aggregate regression (Block C),
PostgreSQL, operational adapters, risk policy.

Block B acceptance criteria (tracker §7):

1. Permanent 06 → 07 → 08 test implemented and passing. — Met (§3).
2. Other executable boundaries classified as covered, needs-test, or not-required with justification. — Met (§4).
3. Documentary boundaries classified, no adapters built. — Met (§4.3).
4. Orchestrator review. — Pending.

## 3. Mandatory chain 06 → 07 → 08

File: `tests/integration/test_v1_handoff_06_07_08.py` (14 tests). Re-run fresh
on 2026-12-12: 14 passed. Reviewed against the producer and consumer code:
Stage 06 `handoff/raw_diagnostics_handoff_contract.py`,
`registry/raw_diagnostics_registry.py`, `metrics/performance_metrics_layer.py`;
Stage 07 `src/motor_b_adapter.py`, `normalizer.py`, `fusion_engine.py`,
`risk_handoff.py`, `dry_run.py`; Stage 08 `src/intake.py`, `gates.py`,
`decision_engine.py`, `contracts.py`, `dry_run.py`.

| Claim | Evidence (test names) |
| --- | --- |
| Artifacts built through owning-stage constructors | `test_stage06_builds_raw_diagnostics_handoff_contract` (Stage 06 `calculate_performance_diagnostics` → `create_raw_diagnostics_registry_record` → `create_raw_diagnostics_handoff_contract`); chain fixture uses Stage 07 `run_stage07_dry_run` and Stage 08 `run_stage08_dry_run`. Only synthetic input: one Stage 06 `SimulationResult` |
| Stage 06 diagnostics → Stage 07 Motor B adapter | `test_stage07_motor_b_adapter_accepts_stage06_contract` (`adapter_status = accepted_for_dry_run_only`) |
| Normalization and fusion | `test_traceability_across_06_07_08` (normalized Motor B `source_artifact_id` = Stage 06 `handoff_contract_id`; one Motor B candidate; fused `input_candidate_ids` = all candidates) |
| Stage 08 intake and decision | `test_traceability_across_06_07_08` (`intake_accepted_for_risk_review`, package id lineage), `test_stage08_risk_decision_blocks` |
| End-to-end traceability | `test_traceability_across_06_07_08` (Stage 06 contract → normalized input → candidate → fused → RiskHandoffPackage → Stage 08 input package → decision → audit trace `decision_hash`) |
| Deterministic output | `test_chain_is_deterministic` |
| Blocked governance propagation | `test_blocked_governance_propagates_through_chain`, `test_stage08_risk_decision_blocks` |
| Rejection of invalid, incomplete or bypassed handoffs | `test_stage06_rejects_inconsistent_registry_lineage`, `test_incomplete_stage06_handoff_fails_closed_and_stays_blocked`, `test_invalid_stage06_scope_fails_closed`, `test_stage08_rejects_raw_stage06_contract_bypassing_stage07`, `test_stage08_rejects_stage07_intermediate_artifacts`, `test_stage08_rejects_package_with_wrong_target`, `test_stage08_rejects_package_missing_critical_field`. Bypass of the Stage 07 adapter inside Stage 07 is covered by the pre-existing `07/tests/test_motor_b_raw_diagnostics_adapter.py::test_stage07_no_raw_stage06_without_contractual_adapter` |
| Risk Engine veto against upstream readiness claims | `test_risk_engine_veto_holds_against_optimistic_upstream_claims` (package claims approved, empirical evidence, confidence 0.95, paper ready, handoff open, promoted → decision still `blocked`, `risk_approval=False`, `stage_09_operational_start_allowed=False`, `capital_allocation_ready=False`, `live_trading_ready=False`) |

Review result: no gap in a required assertion. No correction made.

Historical evidence (not re-run in this block): mutation check of 2026-12-12
(tracker §10.2), five mutations of Stage 07/08 code on an isolated copy, each
detected (4, 1, 2, 3, 1 failures); restored copy 14 passed.

Dependencies: none on Parquet, PostgreSQL or external services. Verified by
running the test in an isolated copy with `data/features/` emptied: 14 passed.

## 4. Handoff coverage matrix and D-04 disposition

Classes: COVERED (executable test exists), TARGETED TEST ADDED, DEFERRED
(justified, no V1 test), DOCUMENTARY (no code on at least one side by design).

### 4.1 Executable boundaries

| Boundary | Producer | Consumer | Contract | Existing tests and behavior exercised | Class | D-04 disposition |
| --- | --- | --- | --- | --- | --- | --- |
| 02 → 03 | Stage 02 `flows/ingest_ohlcv_flow.py` upserts PostgreSQL `ohlcv_curated` (`sql/001_create_data_platform_tables.sql`) | Stage 03 `features/ohlcv_loader.py::load_ohlcv_read_only` (read-only `SELECT` via psycopg2) | table `ohlcv_curated`; loader `OHLCV_SELECT_COLUMNS` | Consumer side only, with the loader monkeypatched: `03/tests/test_generate_features_flow_orchestration.py` (flow wiring), `test_ohlcv_validation.py`, `test_ohlcv_gap_validation.py`, `test_freshness_gate.py` (OHLCV frame validation). Static check by inspection: all nine `OHLCV_SELECT_COLUMNS` exist in the `ohlcv_curated` DDL | DEFERRED | No V1 test. Live verification needs PostgreSQL → carried to Block C under D-03. Not connected here |
| 03 → 04 | Stage 03 feature snapshot (Parquet + manifest) | Stage 04 `research/research_dataset_builder.py::build_research_dataset(features: DataFrame, ...)` and other in-memory functions | key columns `symbol`, `timeframe`, `timestamp` (`DEFAULT_KEY_COLUMNS`) | Stage 04 unit tests on in-memory frames (`test_research_dataset_builder.py`, `test_regime_analysis.py`). No Stage 04 code reads Stage 03 output (no Parquet/SQL access in `04 Research Layer/` outside tests). By inspection, the local snapshot `BTCUSDT/1d` Parquet has 37 columns including the three keys | DEFERRED | No V1 test. The V1 implementation has no executable producer-to-consumer wiring; the interface is a DataFrame shape contract. Wiring is V2 empirical-research work (MASTER_STATUS §9 step 3) |
| 03 → 06 | Stage 03 manifest `manifests/feature_snapshot_technical_v1_1_0_0_20260608_163510.json`, schema `schemas/feature_snapshot_manifest_schema.json`, four Parquet files | Stage 06 `loaders/feature_snapshot_loader.py`, `validators/`, `packages/input_package_builder.py` | manifest schema + declared `parquet_paths` | `06/tests/test_feature_snapshot_loader.py`, `test_manifest_validator.py`, `test_input_package_builder.py` (manifest validation, schema, loading, package building); used indirectly by five more Stage 06 files | COVERED | Rely on existing tests. F-17 applies (§5) |
| 04 → 05 | Stage 04 `research/hypothesis_registry.py::VALID_STATUSES`, `research/findings_registry.py::VALID_STATUSES` | Stage 05 `strategy/inputs_contract.py::SourceStatus`, `decide_strategy_input_eligibility` | lifecycle vocabulary copied in Stage 05; no import | none before this block | TARGETED TEST ADDED | `tests/integration/test_v1_handoff_04_05_status_vocabulary.py` (§4.2). Reason: Stage 05 keeps a hand-maintained copy; drift would be silent |
| 04 → 07 | Stage 04 `research/regime_analysis.py::analyze_regimes` (DataFrame summaries) | Stage 07 Motor A `MotorAContextMock` (`src/contracts.py`), built from Stage 07's own mock payload | `07/docs/03_motor_a_context_regime_activation.md` §6: Motor A "may consume" Regime Detection v1 context when available | Stage 07 tests use `regime_source = stage07_mock_fixture`; no Stage 04 artifact type matches the Motor A input | DEFERRED | No V1 test. No executable contract exists in V1 on either side; real Motor A input is V2 (MASTER_STATUS §3, §9) |
| 05 → 06 | Stage 05 `reports/strategy_dossier.py` (`StrategyDossier`, built by Stage 05 constructors in `mockups/strategy_dossier_mockups.py`) | Stage 06 `adapters/strategy_dossier_adapter.py` | `05/docs/33_strategy_dossier_handoff_contract.md` | `06/tests/test_strategy_dossier_adapter.py` (22: lineage, governance restrictions, identity, archive/deprecation, feature and series compatibility, no mutation); `06/tests/test_strategy_dossier_adapter_stage05_validation.py` (4, added in Block A: Stage 05 `validate_strategy_dossier` applied at Stage 06 intake; empty sections, mismatched candidate ID and unrecognized handoff status rejected; valid dossier passes with non-operational governance) | COVERED | Rely on existing tests. F-17 applies (§5) |
| 06 → 07 → 08 | see §3 | see §3 | `07/docs/14_motor_b_raw_diagnostics_adapter_contract.md`; Stage 08 intake | §3 | COVERED | Mandatory test (Block B) |

### 4.2 Targeted 04 → 05 test

File: `tests/integration/test_v1_handoff_04_05_status_vocabulary.py` (19 tests
after parametrization). Reads Stage 04 `VALID_STATUSES` from both registries by
loading the modules from their files, and Stage 05 values from `SourceStatus`.
No second list is hard-coded. Stage 05 eligibility code is not changed; the
test only checks that, for each input type, exactly one Stage 04 status makes
the Stage 05 fictitious hypothesis/finding eligible.

| Test | Invariant |
| --- | --- |
| `test_stage04_vocabularies_are_loaded` | both Stage 04 vocabularies are non-empty |
| `test_every_stage04_status_is_known_to_stage05[...]` (8) | every status Stage 04 can emit is defined in Stage 05 |
| `test_every_stage05_status_is_emitted_by_stage04[...]` (8) | Stage 05 defines no status Stage 04 cannot emit |
| `test_exactly_one_stage04_hypothesis_status_is_eligible_in_stage05` | eligibility maps to exactly one Stage 04 hypothesis status |
| `test_exactly_one_stage04_finding_status_is_eligible_in_stage05` | eligibility maps to exactly one Stage 04 finding status |

Fresh result: 19 passed. Independent of market data, Parquet, PostgreSQL and
external services.

Mismatch detection, isolated copy outside the repository (deleted after use):

| Mutation | Result | Failing tests |
| --- | --- | --- |
| Baseline copy | 19 passed | — |
| M1 Stage 04 hypothesis status `promoted_for_strategy_review` renamed `promoted_for_strategy_design` | 3 failed | `..._known_to_stage05[promoted_for_strategy_design]`, `..._emitted_by_stage04[promoted_for_strategy_review]`, `test_exactly_one_stage04_hypothesis_status_is_eligible_in_stage05` |
| M2 Stage 04 finding status `needs_rework` added | 1 failed | `..._known_to_stage05[needs_rework]` |
| M3 Stage 05 `SourceStatus.OBSERVED` removed | 1 failed | `..._known_to_stage05[observed]` |
| M4 Stage 05 finding eligibility widened to also admit `under_review` | 1 failed | `test_exactly_one_stage04_finding_status_is_eligible_in_stage05` |
| Restored copy | 19 passed | — |

### 4.3 Documentary boundaries (verified on both sides)

| Boundary | Producer side | Consumer side | State | Code |
| --- | --- | --- | --- | --- |
| 08 → 09 | `08 Risk Engine/docs/99_risk_engine_closure.md` L18 `handoff_to_09 = blocked`, L20 `stage_09_operational_start_allowed = false`; code `08/src/contracts.py` L14 `HANDOFF_TO_09 = "blocked"`, L16 `STAGE_09_OPERATIONAL_START_ALLOWED = False` (exercised in §3) | `09 Paper Trading/docs/01_input_risk_handoff_contract.md` (input boundary from Stage 08; `risk_decision_status = blocked` L101); `09/docs/99_paper_trading_closure.md` L114–115 | blocked | Stage 09 has no code (`.gitkeep` and docs only) |
| 09 → 10 | `09/docs/99_paper_trading_closure.md` L116 `handoff_to_10 = documentary_only`, L117 `stage_10_operational_start_allowed = false` | `10 Dashboard + Monitoreo/docs/10A_diagnosis_and_blueprint_alignment.md` L24, L44, L71; `10/docs/99_dashboard_monitoring_closure.md` L85, L101; prototype fixture `10/prototype/src/fixtures/governance.ts` L121–134 cites 09 closure L116 | documentary_only | Stage 10 prototype displays documentary fixtures only; no adapter |
| 10 → 11 | `10/docs/99_dashboard_monitoring_closure.md` L94 `handoff_to_11 = documentary_only`, L95 and L154 `stage_11_operational_start_allowed = false` | `11 Live Small + Escalamiento/docs/01_input_contracts_governance_state.md` L66, L119–120, L148 | documentary_only | Stage 11 has no code |

All three remain DOCUMENTARY. No operational adapter built.

## 5. F-17 dependency (local, untracked Parquet)

Measured 2026-12-12 by running the Stage 06 suite in an isolated copy with
`data/features/` empty (as in a clean checkout):

| Scope | With local Parquet | Without |
| --- | --- | --- |
| Stage 06 full suite | 286 passed | 177 failed, 109 passed |
| Failure cause | — | 174 × `FileNotFoundError: declared parquet file does not exist`, 3 × `FileNotFoundError` on the same path |

Stage 06 files with failures without Parquet: `test_execution_assumptions`
(27), `test_feature_snapshot_loader` (9 of 12), `test_gap_aware_simulation_core`
(45 of 46), `test_input_package_builder` (17), `test_pre_execution_governance_gate`
(22), `test_strategy_dossier_adapter` (22), `test_strategy_dossier_adapter_stage05_validation`
(4), `test_temporal_admissibility_validator` (31). Unaffected:
`test_manifest_validator`, `test_motor_b_output_contract`,
`test_performance_metrics_layer`, `test_raw_diagnostics_handoff_contract`,
`test_raw_diagnostics_registry`.

Therefore the 03 → 06 and 05 → 06 coverage claims hold on the owner machine
but are not reproducible from a clean checkout. Not dependent on Parquet:
both integration tests (14 and 19), Stage 05 (108), Stage 07 (15) — all
confirmed in the same empty-data copy.

## 6. Commands and results

Scope clarification (rev 0.2): the full Stage 06 suite was executed in this
block only to diagnose and quantify F-17 (§5). The V1 aggregate regression is
Block C (`V1_CLOSURE_C_FINAL_REGRESSION.md`).

All fresh executions on 2026-12-12 with the final environment (§1). Totals are
separate and not summed.

| Suite | Command (from) | Result | Supports |
| --- | --- | --- | --- |
| S1 | `python -m pytest tests/integration/test_v1_handoff_06_07_08.py -q -p no:cacheprovider` (root) | 14 passed | §3 |
| S2 | `python -m pytest tests/integration/test_v1_handoff_04_05_status_vocabulary.py -q -p no:cacheprovider` (root) | 19 passed | 04 → 05 |
| S3 | `python -m pytest tests -q -p no:cacheprovider` (`07 Signal Fusion + LLM Motors/`) | 15 passed | 06 → 07 bypass test |
| S4 | same (`08 Risk Engine/`) | 16 passed | 07 → 08, 08 → 09 constants |
| S5 | same (`05 Strategy Engine/`) | 108 passed | 04 → 05, 05 → 06 producer |
| S6 | `python -m pytest "06 Backtesting Engine/tests/test_strategy_dossier_adapter.py" "06 Backtesting Engine/tests/test_strategy_dossier_adapter_stage05_validation.py" -q -p no:cacheprovider` (root) | 26 passed | 05 → 06 (F-17) |
| S7 | `python -m pytest ".../test_feature_snapshot_loader.py" ".../test_manifest_validator.py" ".../test_input_package_builder.py" -q -p no:cacheprovider` (root, Stage 06 tests) | 47 passed | 03 → 06 (F-17) |
| S8 | `python -m pytest ".../test_raw_diagnostics_handoff_contract.py" ".../test_raw_diagnostics_registry.py" ".../test_motor_b_output_contract.py" -q -p no:cacheprovider` (root, Stage 06 tests) | 63 passed | 06 producer side |
| S9 | `python -m pytest tests/test_ohlcv_validation.py tests/test_ohlcv_gap_validation.py tests/test_generate_features_flow_orchestration.py tests/test_freshness_gate.py -q -p no:cacheprovider` (`03 Feature Engineering/`) | 21 passed | 02 → 03 consumer side |
| S10 | `python -m pytest tests/test_hypothesis_registry.py tests/test_findings_registry.py tests/test_research_dataset_builder.py tests/test_regime_analysis.py -q -p no:cacheprovider` (`04 Research Layer/`) | 54 passed | 03 → 04, 04 → 05, 04 → 07 producer side |

Environment note on S9: the first run, without Prefect installed, gave 6 failed
/ 15 passed, all `AttributeError: 'function' object has no attribute 'fn'` in
`test_generate_features_flow_orchestration.py` (known finding H02: the Prefect
fallback decorator omits `.fn`). After installing `prefect==3.6.29` (the
version pinned in `poetry.lock`) in the isolated venv, 21 passed. S1–S10 were
then re-run with Prefect installed; all results above are from that run.

Not run in this block (by scope): full Stage 02, 03, 04 and 06 suites, the
PostgreSQL connection test, Stage 10 typecheck/build/browser checks, Stage 11
documentary gates. These belong to Block C.

## 7. Findings and limitations

| ID | Severity | Item | Status |
| --- | --- | --- | --- |
| F-03 | Blocker (original) | No permanent 06 → 07 → 08 test | Addressed; awaiting Block B acceptance |
| F-04 | Major | MASTER_STATUS §8 understates cross-stage coverage (03 → 06, 05 → 06 are covered) | Confirmed; correction in Block D |
| F-17 | Major | Stage 06: 177 of 286 tests require local untracked Parquet | Quantified (§5); reproducibility limitation for Block C/D |
| F-18 | Info | Stages 06/07/08 share top-level module names | Recorded; V2 packaging item |
| B-01 | Info | Stage 03 orchestration tests need `prefect==3.6.29` installed; without it 6 fail (H02) | Recorded for Block C environment setup |
| B-02 | Info | 02 → 03, 03 → 04 and 04 → 07 have no executable producer-consumer test in V1 | Deferred with justification (§4.1); 02 → 03 live check under D-03 |

## 8. Changed files in this block

| Status | File |
| --- | --- |
| ?? (new) | `tests/integration/test_v1_handoff_04_05_status_vocabulary.py` |
| ?? (new) | `99 History/V1_CLOSURE_B_INTEGRATION.md` (this file) |
| M | `99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md` (Block A acceptance, Block B entry) |
| M | `99 History/V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md` (Block A acceptance, §10) |
| M | `05 Strategy Engine/docs/09_strategy_quality_gates.md` (rubric status line: accepted with Block A) |

No application code, contract or pre-existing test was modified in this
block. `git diff --check` and the whitespace check on new files: see §9.

## 9. Git status (after this document was written)

HEAD `b35b369`. `git diff --check`: clean. Trailing-whitespace check on the
two new files: clean. Nothing staged, committed or pushed by the executor.

```text
 M "05 Strategy Engine/docs/09_strategy_quality_gates.md"
 M "99 History/V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md"
 M "99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md"
?? .claude/settings.local.json
?? "99 History/V1_CLOSURE_B_INTEGRATION.md"
?? tests/integration/test_v1_handoff_04_05_status_vocabulary.py
```

`.claude/settings.local.json` is owner tooling and should not be committed.

## 10. Recommendation

Block B is READY FOR AUDITOR AND OWNER REVIEW. No blocker remains inside
Block B's scope. Items carried forward, not blocking B:

- D-03 (PostgreSQL, 02 → 03 live check) → Block C.
- F-17 reproducibility limitation → Block C quantification is done (§5); disposition in Block D.
- B-01 Prefect environment requirement → Block C setup.
- F-04 MASTER_STATUS §8 correction → Block D.

## 11. Status table

| Block | Status | Remaining to close |
| --- | --- | --- |
| Initial Closure Baseline | CLOSED | — |
| A — Stage 05 external audit | CLOSED (owner accepted 2026-12-12 after ChatGPT review) | Store the original audit report when provided (traceability, non-blocking) |
| B — Cross-stage integration | READY FOR AUDITOR AND OWNER REVIEW | Auditor and owner acceptance of this document |
| C — Aggregate regression | WAITING ON B | Full suites; D-03; Prefect setup (B-01); F-17 reporting |
| D — Documentation and Closure Package | WAITING ON C | F-04 to F-18; D-02, D-05 |
| E — Final architectural audit | WAITING ON A–D | Independent review |
| F — Owner acceptance and manual commit | WAITING ON E | Owner acceptance and commit |

## 12. Revision history

| Rev | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-12 | Initial Block B evidence, ready for review. |
| 0.2 | 2026-12-12 | Owner acceptance recorded; scope clarification on the full Stage 06 run (§6). |
