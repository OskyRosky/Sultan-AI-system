# 10 Dashboard + Monitoreo — 04 Audit and Replay Surface Contract

- Block: 10.4
- Status: final; reviewed in 10.D (2026-12-05, `10D_closeout_review.md`); Stage 10 closed by `99_dashboard_monitoring_closure.md`
- Prototype: `prototype/src/fixtures/trace.ts`, `prototype/src/app/trace/[kind]/[id]/page.tsx`

## 1. Scope

Stage 10 defines how audit and trace metadata are presented and navigated.
It does not record decisions, persist artifacts, or run replay. The upstream
authorities are `07 …/docs/11_audit_traceability_replay_metadata.md` and
`08 …/docs/14_audit_traceability_and_risk_decision_replay.md`.

## 2. Provenance interfaces

| Interface | Fields |
|---|---|
| `ProvenanceRef` | stage, block, artifact type, artifact ID (nullable), artifact hash (nullable), schema version (nullable + gap code), code commit, repository path, locator |
| `DecisionRecordRef` | decision ID (nullable), decision status (raw), `reason_codes` (raw), `blocking_gaps` (raw), `forbidden_downstream_usage`, `non_approval_statement`, owner |
| `TimestampSet` | `generated_at`, `as_of`, `dry_run_timestamp`; a fixed dry-run constant is flagged as such (`DRY_RUN_TIMESTAMP = "2026-06-21T00:00:00Z"` in 07, `"2026-06-22T00:00:00Z"` in 08) |
| `InputVersionRefs` | snapshot ID, feature set and version, code commit, manifest path, rule and policy versions, prompt versions |
| `TraceNode` | ID, step, producer, owner, artifact type, identifier (or null), identifier source, link status, synthetic flag, metadata (raw), decision reason (raw), gap, sources |
| `TraceEdge` | from, to, link field, definition sources, verification, link status, note |

## 3. Link verification (10.C)

### 3.1 Stage 07 normalized candidate → Motor B input

**Result: resolved by source definition.**

- `NormalizedSignalCandidate.source_input_id` (`07 …/src/contracts.py` L158) is set to `NormalizedMotorBInput.normalized_input_id` in `_candidate_from_motor_b` (`07 …/src/normalizer.py` L103).
- Candidates from Motor A and Motor C use the same field; `source_motor = "MotorB"` disambiguates (normalizer L101–103).
- The next hop, `NormalizedMotorBInput.source_artifact_id`, is set from the Stage 06 `handoff_contract_id` (normalizer L46). It is typed nullable (contracts L125).
- `FusedSignalCandidate.input_candidate_ids` (contracts L178) and `RiskHandoffPackage.related_fused_signal_candidate_id` (L214) continue the chain.

### 3.2 Stage 06 snapshot ID → Stage 03 manifest namespace

**Result: compatible by construction for real runs; unresolved for the documented example.**

- The Stage 06 manifest validator reads `payload["snapshot_id"]` directly from the Stage 03 manifest (`06 …/loaders/manifest_validator.py` L115).
- The loader carries it (`06 …/loaders/feature_snapshot_loader.py` L101) into `InputPackageLineage.snapshot_id` (`06 …/packages/input_package_builder.py` L221), whose fields mirror the manifest keys (`code_commit`, `feature_version`, `gap_report_reference`, `quality_report_reference`, `warmup_policy`).
- `RawDiagnosticsHandoffContract.snapshot_id` (`06 …/handoff/raw_diagnostics_handoff_contract.py` L40, L87) receives it. The adapter copies it to Stage 07 (`07 …/src/motor_b_adapter.py` L92).
- The only checked-in manifest ID is `feature_snapshot_technical_v1_1_0_0_20260608_163510`.
- Fixture values are `snapshot-1` (06 tests, e.g. `tests/test_raw_diagnostics_handoff_contract.py` L69) and `snapshot-mock-001` (`07 …/src/dry_run.py` L81). Neither belongs to the Stage 03 namespace.
- `99 History/MASTER_STATUS.md` §8 does not record which snapshot ID the 2026-12-01 check used.

Consequence: the prototype shows the snapshot node as a visible gap
(`not_persisted:value_not_recorded`) and does not join the example to the real manifest.

### 3.3 Signal → risk decision

No forward pointer exists. The decision is reached by reverse lookup:
`RiskHandoffPackage.risk_handoff_package_id` ← `Stage08InputPackage.source_risk_handoff_package_id`
(`08 …/src/contracts.py` L49) ← `Stage08RiskDecision.related_stage08_input_package_id` (L80).
The reverse index belongs to the future read API, not to the producers.

### 3.4 Risk decision → execution

No link field and no producer (Motor E is contract only; 09 closure §Scope Not Implemented). Terminal state `not_produced`.

## 4. Link statuses and missing-link behaviour

| Status | Meaning | Behaviour |
|---|---|---|
| `resolved` | Reference present, artifact found, hash matches | Normal node |
| `missing_reference` | Link field is null in the artifact | Gap card; branch ends |
| `not_persisted` | Artifact or value was not kept; sub-reason `value_not_recorded` when the record omits the value | Gap card; ID shown as text, not clickable |
| `not_produced` | No producer exists | Terminal card |
| `ambiguous` | Lookup returns more than one candidate | List candidates; never auto-select |
| `integrity_mismatch` | Hash differs from the recorded hash | Rejection card shown before content |

`synthetic` is a separate flag on a node, not a link status. Any gap preserves
or hardens blocking. Gaps are never filled by inference. The Stage 08 decision
and owner remain pinned above the chain.

### 4.1 Statuses evidenced by the documented example

The example is the 2026-12-01 contract check (`99 History/MASTER_STATUS.md` §8, L222–239), presented as a documentary example with synthetic origin.

| Node | Identifier (as cited) | Link status | Synthetic |
|---|---|---|---|
| Source snapshot and version | not recorded | `not_persisted` (`value_not_recorded`) | yes |
| Motor B diagnostic | `raw-handoff-5f313d01d02fb577` (L229) | `not_persisted` | yes |
| Stage 07 normalization | not recorded; `adapter_status = accepted_for_dry_run_only` (L230) | `not_persisted` | yes |
| Fused signal and risk handoff | `risk-handoff-package-72f4d1ee28e33fee`, status `blocked` (L231) | `not_persisted` | yes |
| Risk decision | not recorded; `risk_decision_status = blocked`, `handoff_to_09 = blocked`, `stage_09_operational_start_allowed = False` (L233) | `not_persisted` | yes |
| Execution | — | `not_produced` | no |

Not evidenced by this example and therefore not rendered on nodes: `resolved`,
`missing_reference`, `ambiguous`, `integrity_mismatch`. They are defined here
and listed in the prototype's legend as "No evidenciado en este ejemplo".

The `reason_codes` of the example run were not recorded. The record attributes
the block to `evidence_completeness_level = framework_only` (L236–239). The
prototype states this and does not invent reason codes.

## 5. Raw status mappings for display

Rules: the visible text is always the raw value; the display class only selects
the badge colour; no class conveys approval; unmapped values render as
`unmapped` with the raw value.

### 5.1 Stage 07 `replay_status` (07 doc 11 §23)

| Raw value | Display class |
|---|---|
| `replay_available` | reconstructed |
| `replay_available_with_limitations` | limited |
| `replay_degraded_missing_artifact` | degraded |
| `replay_degraded_missing_timestamp` | degraded |
| `replay_degraded_missing_schema_version` | degraded |
| `replay_degraded_missing_prompt_metadata` | degraded |
| `replay_degraded_model_unavailable` | degraded |
| `replay_unavailable_missing_source_artifacts` | unavailable |
| `replay_unavailable_contract_violation` | unavailable |
| `replay_unavailable_unversioned_payload` | unavailable |
| `replay_rejected_integrity_failure` | failed |

### 5.2 Stage 08 replay status taxonomy (08 doc 14 §Replay Status Taxonomy)

| Raw value | Display class |
|---|---|
| `replay_not_attempted` | not_attempted |
| `replay_successful_blocking_preserved` | reconstructed (shown with "blocking preserved"; never green) |
| `replay_successful_veto_preserved` | reconstructed |
| `replay_successful_review_required_preserved` | reconstructed |
| `replay_incomplete_missing_refs` | degraded |
| `replay_incomplete_missing_policy_version` | degraded |
| `replay_incomplete_missing_evidence_record` | degraded |
| `replay_incomplete_missing_confidence_record` | degraded |
| `replay_incomplete_missing_human_review_record` | degraded |
| `replay_incomplete_missing_risk_decision_record` | degraded |
| `replay_failed_source_conflict` | failed |
| `replay_failed_contract_violation` | failed |
| `replay_failed_unversioned_artifacts` | failed |
| `replay_failed_unauditable_decision` | failed |
| `replay_requires_human_review` | limited |
| `replay_requires_risk_engine_review` | limited |
| `replay_blocked_under_framework_only` | blocked |

Prohibited under `framework_only` (08 doc 14): `replay_approved`,
`replay_paper_trading_approved`, `replay_execution_approved`,
`replay_capital_allocation_approved`, `replay_strategy_promoted`,
`replay_handoff_to_09_approved`. If received, Stage 10 renders them as
`failed` with reason `prohibited_status_under_framework_only` and keeps the raw value.

### 5.3 Governance vocabulary

`promotion_status` (08, canonical) and `strategy_promotion_status` (07, 09) are
both shown raw and never merged. `live_trading_status = blocked` (08) and
`= not_allowed` (09) are both shown raw.

## 6. Inspection is not replay

V1 supports inspection of trace metadata and documentary reconstruction of why
the synthetic chain is blocked. Historical replay ("reproducir exactamente el
estado del sistema en cualquier instante pasado", Blueprint T3) is unavailable.
No stage recorded a `replay_status` for the example, and Stage 10 does not assign one.

## 7. Evidence needed for V2 replay

1. Immutable persistence of every chain artifact with ID and hash.
2. Real `schema_version` and `generated_at` on each artifact (today: fixed `DRY_RUN_TIMESTAMP`).
3. `snapshot_id`, `code_commit` and `strategy_version` recorded on the Motor B diagnostic.
4. Rule and policy versions of 07 and 08 at decision time.
5. Persisted `reason_codes` and `blocking_gaps` on `Stage08RiskDecision`, plus a persisted Stage 08 handoff artifact (09 closure L196).
6. Prompt and model metadata for Motor C (07 doc 11 §14).
7. Reverse index signal → decision in the read API.
8. Motor E execution records, once Motor E exists.
