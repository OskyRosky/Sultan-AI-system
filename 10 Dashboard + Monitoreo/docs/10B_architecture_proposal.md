# 10.B — Architecture Proposal (archived record)

- Stage: `10 Dashboard + Monitoreo`
- Phase: 10.B, architecture proposal
- Delivered: 2026-12-04 (America/Costa_Rica), in chat, to the orchestrators
- Repository state: HEAD `5cac385`, worktree `?? .claude/` (unchanged)
- Archived: 2026-12-04 during 10.C

> Provenance. Condensed transcription of the 10.B proposal delivered in the
> session chat (source available in the authoring session; not a
> reconstruction). Decisions and structures are preserved; the full read
> contracts are carried into `01_input_handoff_state_registry.md` and
> `02_operational_questions_views_navigation.md`. Section 6 is new: it lists
> the amendments introduced by the 10.C assignment.

## 1. Scope

Stage 10 V1 is documentation and contracts. Target stack, named but not built in V1:
Next.js (App Router), React, TypeScript, Tailwind CSS, shadcn/ui, Apache ECharts; FastAPI GET-only read API.
Every view is read-only and every field names its owner.

## 2. Navigation map

| Route | View | Questions |
|---|---|---|
| `/` | Readiness Overview (plus Paper Promotion Gate) | Q10 |
| `/context` | Market Context | Q1, Q6 |
| `/signals` | Signals and Motor Activity | Q2, Q7 |
| `/portfolio` | Portfolio Risk and Performance | Q3, Q4, Q5 |
| `/data-health` | Data Pipelines and Feeds | Q8 |
| `/changes` | Daily Change Log | Q9 |
| `/trace/[kind]/[id]` | Trace Explorer | investigation |

Charts render only when `availability = available` and `value_origin = measured`; otherwise a designed empty state; never zero-filled.

## 3. Investigation chain

Hop 1 `FusedSignalCandidate.input_candidate_ids` → `NormalizedSignalCandidate`; hop 2 normalized candidate → `NormalizedMotorBInput` (field to confirm); hop 3 `source_artifact_id` (nullable) → `RawDiagnosticsHandoffContract`; hop 4 raw handoff → 06 input package (`snapshot_id`, `code_commit`, `manifest_path`); hop 5 → Stage 03 manifest (namespace to confirm); hop 6 reverse lookup to `Stage08RiskDecision`; hop 7 execution: `not_produced`.

Link statuses: `resolved`, `missing_reference`, `not_persisted`, `not_produced`, `integrity_mismatch`, `synthetic`, `ambiguous`. The Stage 08 veto is pinned above the chain.

## 4. Read contracts

Field envelope `Field<T>` (value, value_origin, availability, evaluation, blocking, reason_codes, source with raw_value, as_of, synthetic); five distinct states (declared zero, unknown/unverified, unavailable, blocked, unevaluated); validity rules R1–R6; GET resources per view; `SystemDrawdown` (20% limit, 10% warning, kill-switch) separate from `PaperMddPromotionGate` (< 15%); `StatusView` keeps `source_value` verbatim with a display class for colour only.

## 5. Blocks and decisions

Blocks 10.0–10.6 as in the 10.A record, with the view map and navigation inside 10.2. Decisions raised: D-B1 authorization; D-B2 contract format; D-B3 Q5 limits; D-B4 time basis for windows; D-B5 control commands; D-B6 MASTER_STATUS correction; D-B7 UI language.

## 6. Amendments introduced by the 10.C assignment

| # | Amendment | Effect on 10.A / 10.B |
|---|---|---|
| A1 | V1 now includes a navigable local prototype in `10 Dashboard + Monitoreo/prototype/` built with the target frontend stack and typed local fixtures | Supersedes "no scaffolding in V1" (10.B §0) and "no executable artifact recommended" (10.A §5). The prototype is a design deliverable, not a runtime. |
| A2 | D-B1 resolved: the assignment authorizes bounded 10.C work; recorded in `00 Inicio/03_decision_log.md` | — |
| A3 | D-B3 resolved conditionally on source verification: 20% system limit and derived 10% warning shown as rules; `< 15%` paper MDD shown as an unevaluated promotion criterion | Sources verified (Memo §5.1, §7.2; Blueprint §8 Q5) |
| A4 | D-B7 resolved: Spanish visible labels, questions verbatim in Spanish, English technical documentation | — |
| A5 | D-B2 resolved in practice: Markdown contracts plus typed TypeScript fixtures; rules R1–R6 enforced at build time by the fixture model. No OpenAPI or JSON Schema file | — |
| A6 | Hop 2 and the hop-5 namespace verified (see `04_audit_replay_surface_contract.md` §3) | Confirmation items closed |
| A7 | `synthetic` is a separate flag, not a link status; `not_persisted` gains the sub-reason `value_not_recorded` | Refines 10.B §2.3 |
| A8 | D-B5 decided by the assignment: control commands deferred and subordinate to Risk Engine and kill-switch authority | — |

Still open: D-B4 (window boundaries), D-B6 (MASTER_STATUS scheduler correction beyond the 10.C annotation), D13 block naming confirmation.
