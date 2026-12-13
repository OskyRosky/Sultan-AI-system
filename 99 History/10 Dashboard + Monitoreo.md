# 10 Dashboard + Monitoreo — Historical Record

- Stage: `10 Dashboard + Monitoreo`
- Document revision: 1.6
- Reconciled on: 2026-12-01 (America/Costa_Rica)
- Last updated on: 2026-12-12 (America/Costa_Rica), V1 closure Block D reconciliation
- Execution timestamp: 2026-12-02 UTC (reconciliation); 2026-12-05 UTC (10.C verification)
- Verification method: direct read-only repository inspection; prototype build and browser checks in the authoring workspace; 10.D closeout review; owner local launch and visual acceptance (owner-reported)

## 1. Original objective and Blueprint alignment

Blueprint Capa 9 (Monitoreo, Dashboard y Alertas). Observability for the
whole system: what it is doing, why, and whether anything is wrong.

## 2. Scope and responsibilities

Per the Blueprint, this stage answers the 10 operational dashboard questions
and provides the Audit Engine and Replay Engine surfaces. The V1 scope, per
`00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md`, is to
open and close it as a dashboard/monitoring framework. Real monitoring,
alerts and performance tracking are V2.

Amendment A1 (2026-12-04): V1 also includes a navigable local prototype on
typed documentary fixtures, as a design reference. It is non-operational.

## 3. Historical development summary

The directory was created during the 2026-05-31 repository cleanup, when
`08 Dashboard + Monitoreo` was renamed to `10 Dashboard + Monitoreo`. It
contained only `.gitkeep` until December 2026. Stage 10 was identified as the
next stage to build immediately before the project paused on 2026-06-22.

Milestones (2026-12-04, America/Costa_Rica):

| Phase | Result | Record |
|---|---|---|
| 10.A Diagnosis and Blueprint alignment | Delivered read-only at HEAD `5cac385` | [10A record](<../10 Dashboard + Monitoreo/docs/10A_diagnosis_and_blueprint_alignment.md>) |
| 10.B Architecture proposal | Delivered; view map, read contracts, seven blocks | [10B record](<../10 Dashboard + Monitoreo/docs/10B_architecture_proposal.md>) |
| 10.C Contracts and prototype | Delivered for review: contracts 00–05 and the local prototype | This record, §5 |
| 10.C enhancement: Precios históricos (2026-12-05) | Delivered: read-only historical OHLCV view from a Stage 02 curated Parquet export | [02 §6](<../10 Dashboard + Monitoreo/docs/02_operational_questions_views_navigation.md>), [05 Gate 12](<../10 Dashboard + Monitoreo/docs/05_quality_gates.md>) |
| 10.D Closeout review | Complete (2026-12-05): no material blockers | [10D record](<../10 Dashboard + Monitoreo/docs/10D_closeout_review.md>) |
| 10.E Stage closure | Closed (2026-12-05) with documentary handoff to Stage 11 | [99 closure](<../10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md>) |

## 4. Major architectural decisions

- Bounded 10.C work authorized by the orchestrators on 2026-12-04 (decision log entry of that date).
- Target stack: Next.js App Router, React, TypeScript, Tailwind CSS, shadcn/ui, Apache ECharts; FastAPI as the documented read API (not implemented).
- Seven routes cover the ten questions: `/` (Q10), `/context` (Q1, Q6), `/signals` (Q2, Q7), `/portfolio` (Q3–Q5), `/data-health` (Q8), `/changes` (Q9), `/trace/[kind]/[id]`.
- Field envelope with five distinct evidence cases (declared zero, unverified, unavailable, blocked, unevaluated) and rules R1–R8 enforced at build time.
- System drawdown (Q5: 20% limit, 10% warning) is kept separate from the paper MDD promotion criterion (Q10: `< 15%`, unevaluated).
- Synthetic origin is a flag separate from link status. The Stage 08 veto stays pinned above every trace.
- Spanish interface labels with the ten questions verbatim; English technical documentation.
- Control commands `/pausar` and `/reanudar` deferred and subordinate to Risk Engine and kill-switch authority.

## 5. Implemented components and relevant files

Contracts (drafts for 10.D):

- [00 Stage charter and Blueprint alignment](<../10 Dashboard + Monitoreo/docs/00_stage_charter_blueprint_alignment.md>)
- [01 Input handoff, state registry and availability semantics](<../10 Dashboard + Monitoreo/docs/01_input_handoff_state_registry.md>)
- [02 Operational questions, views and navigation](<../10 Dashboard + Monitoreo/docs/02_operational_questions_views_navigation.md>)
- [03 Observability and alerting contract](<../10 Dashboard + Monitoreo/docs/03_observability_alerting_contract.md>)
- [04 Audit and replay surface contract](<../10 Dashboard + Monitoreo/docs/04_audit_replay_surface_contract.md>)
- [05 Quality gates](<../10 Dashboard + Monitoreo/docs/05_quality_gates.md>)

Prototype: [`10 Dashboard + Monitoreo/prototype/`](<../10 Dashboard + Monitoreo/prototype/README.md>)
(TypeScript; no Python modules; screenshots in `prototype/screenshots/`).

Supplementary view "Precios históricos" (`/history`), added 2026-12-05 directly below "Contexto de mercado": candlesticks and volume for BTCUSDT and ETHUSDT in 4h and 1d from [`prototype/scripts/export_ohlcv.py`](<../10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py>), screenshots [`history.png`](<../10 Dashboard + Monitoreo/prototype/screenshots/history.png>) and [`history-gap-2018-02.png`](<../10 Dashboard + Monitoreo/prototype/screenshots/history-gap-2018-02.png>).

## 6. Inputs, outputs, dependencies, handoff contracts

- Input: documentary handoff from Stage 09 (`handoff_to_10 = documentary_only`).
- Trace links verified in 10.C: Stage 07 `NormalizedSignalCandidate.source_input_id` = `NormalizedMotorBInput.normalized_input_id` (`07 …/src/normalizer.py` L103); Stage 06 `snapshot_id` is read from the Stage 03 manifest by construction (`06 …/loaders/manifest_validator.py` L115). The 2026-12-01 example did not record its snapshot ID, so that link stays a visible gap.
- Output: documentary handoff to Stage 11 recorded in the [Stage 10 closure](<../10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md>) (`handoff_to_11 = documentary_only`; `stage_11_operational_start_allowed = false`).

## 7. Testing history and current verification results

10.C, authoring workspace (Linux, Node 22.23.5): `tsc --noEmit` pass; `npm run build` pass; clean-checkout `npm ci` + build pass; 93/93 Playwright browser checks on three consecutive runs (desktop 1440×900 and mobile 390×844); negative fixture test fails the build as designed. Details in 05.

2026-12-05 enhancement: source analysis and export run on the owner's machine (Linux VM shell over the repository folder; 4 of 4 pair/interval combinations usable, 0 contract violations, 0 unresolved conflicts, 4h gaps 8 per pair). 127/127 browser checks on three consecutive runs; plotted candles match the curated Parquet for all four combinations; clean-checkout `npm ci` + `npm run build` of the repository copy passed in a scratch folder on the owner's machine (Linux VM, Node 22.23.5).

10.D/10.E (2026-12-05): the owner ran the export and the prototype locally on macOS and accepted it visually (owner-reported; corroborated by the export regenerated at 15:35:26 UTC with identical series SHA-256 and by `prototype/.next/BUILD_ID` at 15:35:33 UTC). This is recorded separately from the 127 authoring-workspace browser checks, which were not run on the macOS host. Closure-time re-run in the authoring workspace: `tsc --noEmit` and `npm run build` pass, 127/127 browser checks. 56/56 cited line references in contracts 00–05 verified against current sources.

## 8. Audit history and resolved findings

10.A raised D1–D14; 10.B raised D-B1–D-B7. Resolved by the 10.C assignment: D1/D-B1 (authorization), D-B2 (Markdown contracts plus typed fixtures), D-B3 (drawdown thresholds, verified against sources), D-B5 (control commands deferred), D-B7 (UI language). 10.D disposition (none blocks Stage 10 closure): D-B4 (window boundaries) carried to V2; D-B6 (MASTER_STATUS scheduler record) carried to the V1 Closure Package; D13 (block naming) adopted as documented; export versioning and the private review preview left to the owner; D8 handed to Stage 11; D14 (Stage 05 audit, permanent integration test) blocks global V1 closure, not Stage 10. See [10D §6–§7](<../10 Dashboard + Monitoreo/docs/10D_closeout_review.md>).

## 9. Relevant Git commits

None by Claude. The owner commits manually.

## 10. Current implementation and closure status

```text
stage_status = dashboard_monitoring_non_operational_framework_complete
closure_status = closed_2026-12-05
prototype_status = accepted_local_non_operational
historical_prices_view = local_read_only_export
handoff_to_11 = documentary_only
stage_11_operational_start_allowed = false
operational_status = non_operational
stage_10_operational_start_allowed = false
```

## 11. Known limitations, gaps, technical debt

- Every runtime answer except Q10 is unavailable or unverified by design.
- The trace explorer uses one documentary example whose artifacts were ephemeral.
- Owner launch and visual acceptance on macOS are owner-reported; no automated checks ran on the macOS host.
- The historical price export is git-ignored derived data; a fresh clone shows the view's empty state until `scripts/export_ohlcv.py` runs. Versioning it is an open decision.
- 4h series have 8 source gaps (16 candles, 2018–2020) per pair, shown unfilled; their cause is not documented in Stage 02.

## 12. Remaining V1 work

None for Stage 10. Status of the global V1 items listed here on 2026-12-05, as of 2026-12-12: Stage 11 closed by owner acceptance (2026-12-05); Stage 05 external audit accepted (Block A); permanent 06 → 07 → 08 integration test added (Block B); aggregate regression accepted (Block C, Stage 10 browser checks 126/127 with system Chrome, favicon 404, C-01); V1 Closure Package proposed in `99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md` (Block D).

- Preserve: `stage_10_operational_start_allowed = false`, no live data feeds, no real alerting, no runtime.

## 13. Deferred V2 work

- FastAPI read API, reverse trace index, real dashboards with live PnL and position data.
- Prometheus/Grafana or equivalent instrumentation; Alertmanager; Telegram or equivalent alerting.
- Persisted audit log, Replay Engine, anomaly detection; real performance tracking.

## 14. Closure criteria

Stage 10 V1 closes when: charter exists, the 10 questions are specified
contractually, audit and replay surfaces are defined, quality gates exist and
pass, a formal closure artifact exists with documentary handoff to Stage 11,
and all operational flags remain false.

## 15. Recommended next actions

Stage 10 is closed. Stage 11 was subsequently built and closed as a blocked
documentary architecture (owner acceptance 2026-12-05). The project is in V1
Final Verification & Closure (`99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md`).
D-B6 (full correction of MASTER_STATUS §11 Uncertainty 4) was carried to the
V1 Closure Package and is dispositioned there (Block D).

Superseded text (revision 1.5): "Stage 10 is closed. The next V1 development
activity is Stage 11 as a blocked documentary architecture; it requires its
own authorization and is not started."

## 16. Evidence references

- `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md`
- `00 Inicio/03_decision_log.md` (entries 2026-12-04 and 2026-12-05)
- `09 Paper Trading/docs/99_paper_trading_closure.md`
- `01 Blueprint + Memo/Blueprint_Maestro_Trading.docx` (Capa 9, T3, §8)
- `01 Blueprint + Memo/Investment_Memo_Trading.docx` (§5.1, §5.2, §7.2)
- `10 Dashboard + Monitoreo/docs/` (10A, 10B, 10D, 00–05, 99)

## 17. Document revision history

| Rev | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-12-01 | Created during Project Recovery & Historical Reconciliation |
| 1.1 | 2026-12-01 | Revision 2 reconciliation. Applied findings H01-H10. Date corrected from the UTC execution timestamp to the America/Costa_Rica reporting timezone. |
| 1.2 | 2026-12-02 | Confirmed as Block 5 and as the next development activity following the boundary document amendment. |
| 1.6 | 2026-12-12 | V1 closure Block D: §12 and §15 updated (Stage 11 closed; global V1 items status; D-B6 pointer); superseded §15 text preserved. |
| 1.5 | 2026-12-05 | 10.D closeout review complete without material blockers; 10.E closure recorded with documentary handoff to Stage 11; owner local launch and visual acceptance recorded separately from the authoring-environment checks; remaining decisions dispositioned. Stage 10 closed as non-operational. |
| 1.4 | 2026-12-05 | Recorded the "Precios históricos" enhancement: verified Stage 02 source, offline export, view, verification results and links. Stage remains non-operational and not closed. |
| 1.3 | 2026-12-04 | Recorded 10.A, 10.B and 10.C milestones, authorization, architecture decisions, prototype location and links to the technical deliverables. Stage remains non-operational and not closed. |
