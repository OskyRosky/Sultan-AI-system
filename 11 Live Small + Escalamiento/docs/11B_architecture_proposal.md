# 11.B — Architecture Proposal

- Stage: `11 Live Small + Escalamiento`
- Phase: 11.B, internal architecture and document inventory
- Recorded: 2026-12-05 (America/Costa_Rica), execution Block 1
- Repository state: HEAD `db7d3fd`, worktree ` M .DS_Store`, `?? .claude/` (pre-existing)
- Status: architecture of the Stage 11 V1 documentary closure, accepted by the owner on 2026-12-05 (`99_live_small_scaling_closure.md` §8)

> Provenance. Sections 1 and 2 condense the 11.A diagnosis delivered in the
> session chat on 2026-12-05 (read-only repository inspection). Section 2 also
> records one source that 11.A did not review (Blueprint §7), found during
> Block 1. Sections 3 to 6 record the architecture used to execute Block 1.

## 1. Diagnosis basis (11.A)

- The pre-Stage 11 historical reconciliation is complete
  (`99 History/MASTER_STATUS.md` §13, item 1, DONE 2026-12-02). The only residue
  handed to Stage 11 is inconsistency D8 (`99 History/11 Live Small + Escalamiento.md`
  §12 vs §14; L139 vs L154 in record rev 1.2), registered as OI-12.
- `11 Live Small + Escalamiento/` contained only `.gitkeep` before Block 1.
- `99 History/V1_STAGE_STATUS_AND_CLOSURE_PLAN.md` does not exist (OI-13).
- `01 Blueprint + Memo/01_investment_memo.md` contains no numeric thresholds.
  The numeric mandate exists only in `Investment_Memo_Trading.docx` (v1.1).
- Material source findings: capital conflict Blueprint vs Memo (OI-01);
  undefined promotion and scaling measurements (OI-02 to OI-10); governance
  terminology difference (OI-11).

## 2. Finding added in Block 1

Blueprint §7 "Reglas de Promoción entre Entornos" defines its own transition
table. Its paper → live-small and live-small → live-scaled conditions, and its
deactivation triggers, are not identical to Memo §7.2. The differences are
recorded in `00_stage_charter_blueprint_alignment.md` §3 and registered as
OI-16. They do not change the proposed architecture.

## 3. Evaluation of the preliminary eight-block proposal

| Preliminary block | Assessment |
|---|---|
| 11.0 Charter & Blueprint Alignment | Kept. Also hosts the open-issues register. |
| 11.1 Input Contracts & Upstream Dependencies | Kept. Also hosts the governance-state registry (reused identifiers only). |
| 11.2 Paper-to-Live Promotion Gates | Widened to all environment transitions (paper → live-small and live-small → live-scaled), plus the human-authorization model. Both transitions are gates with the same evaluation rules. |
| 11.3 Live Small Environment Framework | Widened to both live environments (small and scaled), with source-cited capital and risk limits mapped to the Stage 08 policy registry. |
| 11.4 Risk Limits, Safety Controls & Emergency Policies | Merged with the downgrade and rollback part of 11.5. Limits move to 11.3; kill-switch, deactivation, suspension, downgrade and rollback are one lifecycle. |
| 11.5 Capital Scaling, Downgrade & Rollback | Split: the scaling gate goes to 11.2, downgrade and rollback go to 11.4. |
| 11.6 Quality Gates & Governance Verification | Kept as 11.5. |
| 11.7 Stage Closure & Global V1 Handoff | Kept as 11.99. |

Missing responsibilities in the preliminary proposal: an explicit home for the
human-authorization model and for the open-issues register. Both are covered
without adding blocks. Monitoring and audit requirements are referenced from
Stage 10 (`03`, `04`) inside 11.4 instead of a new block. No new layer, engine,
service or framework is introduced.

## 4. Internal architecture (seven components)

| Component | Content | Main upstream references |
|---|---|---|
| 11.0 | Charter, Blueprint and Memo alignment, authority model, governance baseline, open-issues register | V1/V2 boundary §4, §12, §13; Blueprint §2, §5, §7; Memo §2, §5, §7, §10 |
| 11.1 | Input contracts and governance-state registry | 08 closure (`17`, `99`); 09 closure (`99`); 10 closure (`99`, handoff to 11) |
| 11.2 | Environment transition gates and human-authorization model | Memo §7.2; Blueprint §7; `09/docs/05`; `08/docs/10`, `08/docs/13` |
| 11.3 | Live-small and live-scaled environment boundaries, capital and risk limits | Memo §2, §5; `08/docs/04`, `08/docs/09` |
| 11.4 | Kill-switch, automatic deactivation, suspension, downgrade and rollback; monitoring and audit requirements | Memo §7.2, §10; Blueprint §7; `08/docs/05`, `08/docs/14`; `10/docs/03`, `10/docs/04` |
| 11.5 | Quality gates | `09/docs/06`; `10/docs/05` (pattern) |
| 11.99 | Stage closure and handoff to global V1 verification | V1/V2 boundary §12; MASTER_STATUS §10 |

## 5. Document inventory

| File | Component | Execution block |
|---|---|---|
| `docs/00_stage_charter_blueprint_alignment.md` | 11.0 | Block 1 (delivered) |
| `docs/11B_architecture_proposal.md` | architecture record | Block 1 (delivered) |
| `docs/open_issues_register.md` | 11.0 | Block 1 (delivered); maintained in every block |
| `docs/01_input_contracts_governance_state.md` | 11.1 | Block 2 (delivered) |
| `docs/02_environment_transition_gates_authorization.md` | 11.2 | Block 2 (delivered) |
| `docs/03_live_environments_capital_risk_limits.md` | 11.3 | Block 2 (delivered) |
| `docs/04_suspension_downgrade_rollback.md` | 11.4 | Block 3 (delivered) |
| `docs/05_quality_gates.md` | 11.5 | Block 4 (delivered) |
| `docs/99_live_small_scaling_closure.md` | 11.99 | Block 4 (delivered); accepted by the owner on 2026-12-05 |

The Block 2 assignment placed 11.1, 11.2 and 11.3 in Block 2 and carried
operational responses, suspension, downgrade, rollback and monitoring (11.4)
into Block 3. The placement of 11.5 is decided by the orchestrators.

## 6. Design rules carried into later blocks

1. Every threshold cites Memo or Blueprint by section; no number is created.
2. Where sources conflict or a measurement is undefined, the contract states
   the question and points to the register; it does not select an answer.
3. Missing, unknown or unevaluated means blocked.
4. Existing identifiers are reused; any new Stage 11 identifier is proposed in
   the register and needs orchestrator approval before use.
5. No flag is changed to a permissive value.
6. No code, credentials, exchange connectivity or evaluator is introduced.

## 7. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 1. Records the 11.A diagnosis basis, the Blueprint §7 finding and the seven-component working architecture. |
| 0.2 | 2026-12-05 | Execution Block 2: §5 inventory updated for `01`–`03` (delivered) and `04` (Block 3). |
| 0.3 | 2026-12-05 | Execution Block 3: §5 marks `04` delivered. |
| 0.4 | 2026-12-05 | Execution Block 4: §5 marks `05` and `99` delivered. |
| 0.5 | 2026-12-05 | Status line and §5 row for `99` updated: owner acceptance. Previous status: "working architecture for execution Blocks 1–4; subject to the single Stage 11 acceptance gate at the end of Block 4; not accepted". |
